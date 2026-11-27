# arp_table_py

Parse the output of the `arp` command or `/proc/net/arp` into structured
address-to-interface mappings.

```python
from arp_table_py import parse_arp_command, parse_proc_net_arp

with open("/proc/net/arp") as f:
    entries = parse_proc_net_arp(f.read())

for entry in entries:
    print(entry.ip, entry.mac, entry.interface)

# The same entry type comes back from the command parser.
entries = parse_arp_command("""Address                  HWtype  HWaddress           Flags Mask            Iface
192.168.1.1              ether   00:11:22:33:44:55   C                     eth0
""")
assert entries[0].ip == "192.168.1.1"
```

## Why this exists

The two sources of ARP data on a Linux box disagree about almost everything
that a naive parser would rely on: `/proc/net/arp` is a fixed table with a
header, while `arp` output is a human-oriented table whose column widths and
header text change between net-tools and busybox. Rather than write two
fragile column-index parsers, this library reads each row and identifies the
address, hardware address, and interface by the *shape* of their tokens.

The trade-off is that we only claim IPv4 and colon-separated MAC addresses.
IPv6 neighbours and dash-separated MACs are not parsed, because neither
input format uses them in the common case and supporting them would mean
testing behaviour we cannot exercise here.

## The awkward edge

Rows with an incomplete hardware address, such as the kernel's all-zero
entry or the literal `(incomplete)` that `arp` prints, are skipped rather
than returned with a placeholder MAC. If you need to know that an address
was seen but not resolved, this library will not tell you — it only returns
usable mappings.

## API

- `ArpEntry(ip, mac, interface)` — frozen dataclass; `mac` is lower-cased.
- `parse_proc_net_arp(text) -> list[ArpEntry]`
- `parse_arp_command(text) -> list[ArpEntry]`

## Design notes

The window stores values eagerly rather than keeping running aggregates. Running
sums drift with floating point over long streams, and recomputing from a small
buffer is cheap enough that the drift is not worth the speed.

