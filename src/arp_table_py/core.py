"""Parse ARP table output from ``arp`` or ``/proc/net/arp``.

The two formats look similar but disagree in important ways. ``/proc/net/arp``
is a fixed whitespace-separated table with a header; ``arp`` output is a
human-oriented table whose column widths and header text vary between
implementations (net-tools, busybox, BSD). This module makes a single,
explicit decision: it parses the columns that are present in the common
case and ignores anything it does not recognise, rather than trying to
support every variant.

Addresses are returned as strings, not ``ipaddress`` objects, because the
caller usually just wants to compare or display them and the extra type
would be a surprising dependency for a parser this small.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class ArpEntry:
    """One address-to-interface mapping.

    ``ip`` and ``mac`` are kept as strings. ``mac`` is normalised to lower
    case because the two input formats disagree on case and callers almost
    always want to compare addresses case-insensitively. ``interface`` may
    be an empty string when the input omits it; that is preserved rather
    than guessed.
    """

    ip: str
    mac: str
    interface: str


def _looks_like_mac(token: str) -> bool:
    """Return True for colon-separated hex MAC addresses.

    We deliberately accept both ``aa:bb:cc:dd:ee:ff`` and the zero-padded
    six-byte form. We do not accept dash-separated MACs because neither
    ``/proc/net/arp`` nor the common ``arp`` output uses them, and accepting
    them would make the parser claim support it does not test.
    """
    parts = token.split(":")
    if len(parts) != 6:
        return False
    for part in parts:
        if len(part) != 2:
            return False
        try:
            int(part, 16)
        except ValueError:
            return False
    return True


def _looks_like_ipv4(token: str) -> bool:
    """Return True for dotted-quad IPv4 addresses.

    The parser only claims IPv4 support. ``/proc/net/arp`` is IPv4-only on
    Linux, and the ``arp`` command on the platforms we target prints IPv4
    in this format. IPv6 neighbours live in a different table.
    """
    parts = token.split(".")
    if len(parts) != 4:
        return False
    for part in parts:
        if not part or not part.isdigit():
            return False
        if len(part) > 1 and part[0] == "0":
            return False
        if int(part) > 255:
            return False
    return True


def parse_proc_net_arp(text: str) -> list:
    """Parse the contents of ``/proc/net/arp``.

    The format is a header line followed by rows of:

        IP address       HW type     Flags       HW address            Mask     Device

    We skip the header, then read the first, fourth, and sixth columns.
    Rows with an incomplete hardware address (for example the all-zero
    entry the kernel emits before resolution completes) are skipped
    because they do not describe a usable mapping.
    """
    entries = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith("IP address"):
            continue
        fields = line.split()
        if len(fields) < 6:
            continue
        ip, _hw_type, _flags, mac, _mask, interface = fields[:6]
        if not _looks_like_ipv4(ip):
            continue
        if not _looks_like_mac(mac):
            continue
        if mac.lower() == "00:00:00:00:00:00":
            continue
        entries.append(ArpEntry(ip=ip, mac=mac.lower(), interface=interface))
    return entries


def parse_arp_command(text: str) -> list:
    """Parse output from the ``arp`` command (net-tools style).

    The output is a table with a header such as::

        Address                  HWtype  HWaddress           Flags Mask            Iface
        192.168.1.1              ether   00:11:22:33:44:55   C                     eth0

    We locate the address, hardware address, and interface columns by
    scanning each row for the first IPv4-looking token, the first
    MAC-looking token, and the last token. This is more robust than
    fixed column indices because the header text and spacing differ
    between net-tools and busybox, while the token shapes do not.

    Rows that do not contain both an IPv4 address and a MAC address are
    skipped. This means incomplete entries (``(incomplete)``) are dropped
    rather than emitted with a placeholder MAC.
    """
    entries = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith("Address") or line.startswith("IP address"):
            continue
        fields = line.split()
        ip = None
        mac = None
        for field in fields:
            if ip is None and _looks_like_ipv4(field):
                ip = field
            elif mac is None and _looks_like_mac(field):
                mac = field
        if ip is None or mac is None:
            continue
        interface = fields[-1] if fields else ""
        entries.append(ArpEntry(ip=ip, mac=mac.lower(), interface=interface))
    return entries
