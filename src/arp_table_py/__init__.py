"""Public API for arp_table_py.

Only the names re-exported here are considered stable. The implementation
lives in ``arp_table_py.core`` so that the parser can be imported without
pulling in the whole package namespace.
"""

from .core import ArpEntry, parse_arp_command, parse_proc_net_arp

__all__ = ["ArpEntry", "parse_arp_command", "parse_proc_net_arp"]
