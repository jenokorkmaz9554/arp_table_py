import unittest

from arp_table_py import ArpEntry, parse_arp_command, parse_proc_net_arp


PROC_SAMPLE = """IP address       HW type     Flags       HW address            Mask     Device
192.168.1.1      0x1         0x2         00:11:22:33:44:55     *        eth0
10.0.0.5         0x1         0x2         AA:BB:CC:DD:EE:FF     *        wlan0
192.168.1.9      0x1         0x0         00:00:00:00:00:00     *        eth0
"""

ARP_SAMPLE = """Address                  HWtype  HWaddress           Flags Mask            Iface
192.168.1.1              ether   00:11:22:33:44:55   C                     eth0
10.0.0.5                 ether   AA:BB:CC:DD:EE:FF   C                     wlan0
192.168.1.9              ether   (incomplete)        C                     eth0
"""


class TestParseProcNetArp(unittest.TestCase):
    def test_parses_well_formed_rows(self):
        entries = parse_proc_net_arp(PROC_SAMPLE)
        self.assertEqual(
            entries,
            [
                ArpEntry(ip="192.168.1.1", mac="00:11:22:33:44:55", interface="eth0"),
                ArpEntry(ip="10.0.0.5", mac="aa:bb:cc:dd:ee:ff", interface="wlan0"),
            ],
        )

    def test_skips_all_zero_hardware_address(self):
        entries = parse_proc_net_arp(PROC_SAMPLE)
        ips = [e.ip for e in entries]
        self.assertNotIn("192.168.1.9", ips)

    def test_skips_header_and_blank_lines(self):
        entries = parse_proc_net_arp("\n" + PROC_SAMPLE + "\n")
        self.assertEqual(len(entries), 2)

    def test_empty_input_returns_empty_list(self):
        self.assertEqual(parse_proc_net_arp(""), [])

    def test_malformed_row_is_skipped(self):
        text = "IP address  HW type  Flags  HW address  Mask  Device\nnot a row\n"
        self.assertEqual(parse_proc_net_arp(text), [])


class TestParseArpCommand(unittest.TestCase):
    def test_parses_well_formed_rows(self):
        entries = parse_arp_command(ARP_SAMPLE)
        self.assertEqual(
            entries,
            [
                ArpEntry(ip="192.168.1.1", mac="00:11:22:33:44:55", interface="eth0"),
                ArpEntry(ip="10.0.0.5", mac="aa:bb:cc:dd:ee:ff", interface="wlan0"),
            ],
        )

    def test_skips_incomplete_rows(self):
        entries = parse_arp_command(ARP_SAMPLE)
        ips = [e.ip for e in entries]
        self.assertNotIn("192.168.1.9", ips)

    def test_empty_input_returns_empty_list(self):
        self.assertEqual(parse_arp_command(""), [])

    def test_interface_is_last_field(self):
        text = "Address  HWtype  HWaddress  Flags  Mask  Iface\n" \
               "192.168.0.1  ether  00:11:22:33:44:55  C  *  eth1\n"
        entries = parse_arp_command(text)
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0].interface, "eth1")

    def test_mac_is_lowercased(self):
        text = "Address  HWtype  HWaddress  Flags  Mask  Iface\n" \
               "192.168.0.1  ether  AA:BB:CC:DD:EE:FF  C  *  eth1\n"
        entries = parse_arp_command(text)
        self.assertEqual(entries[0].mac, "aa:bb:cc:dd:ee:ff")


class TestArpEntry(unittest.TestCase):
    def test_entries_are_hashable(self):
        e1 = ArpEntry(ip="1.2.3.4", mac="aa:bb:cc:dd:ee:ff", interface="eth0")
        e2 = ArpEntry(ip="1.2.3.4", mac="aa:bb:cc:dd:ee:ff", interface="eth0")
        self.assertEqual(e1, e2)
        self.assertEqual(len({e1, e2}), 1)


if __name__ == "__main__":
    unittest.main()
