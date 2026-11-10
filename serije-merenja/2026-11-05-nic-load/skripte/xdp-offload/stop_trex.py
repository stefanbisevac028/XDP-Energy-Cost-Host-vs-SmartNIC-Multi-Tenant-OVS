import sys
sys.path.insert(0, "/opt/trex/automation/trex_control_plane/interactive")
from trex.stl.api import STLClient
c = STLClient(); c.connect()
try:
    c.acquire(ports=[0], force=True); c.stop(ports=[0]); print("stopped", c.get_stats()[0]["opackets"])
finally:
    c.disconnect()
