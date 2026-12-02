#!/usr/bin/env python3
"""Write overrides/servers.dat: the Multiplayer list a fresh install starts with.
packwiz ships it with preserve = true (only installed if the player has no servers.dat yet),
so nobody's own server list is overwritten. Edit SERVERS and re-run, then tools/packwiz.py."""
import os, struct

SERVERS = [("Ranch & Rails", "wings.ethernode.org:25577")]

def s(x):
    b = x.encode("utf-8"); return struct.pack(">H", len(b)) + b

def build():
    out = b"\x0a" + s("")                      # root compound, empty name
    out += b"\x09" + s("servers") + b"\x0a" + struct.pack(">i", len(SERVERS))   # list of compounds
    for name, ip in SERVERS:
        out += b"\x08" + s("name") + s(name)
        out += b"\x08" + s("ip") + s(ip)
        out += b"\x00"                          # end of this server
    out += b"\x00"                              # end of root
    return out

if __name__ == "__main__":
    p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "overrides", "servers.dat")
    open(p, "wb").write(build())
    print("wrote", p, os.path.getsize(p), "bytes:", SERVERS)
