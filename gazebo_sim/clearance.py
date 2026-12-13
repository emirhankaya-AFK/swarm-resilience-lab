"""Independent planar geometry checks, conservative circular robot envelopes."""
import math
from gazebo_sim.world import WIDTH,HEIGHT,WALLS,FOOTPRINT,SHELF_HALF,MIN_CLEARANCE

def point_rectangle_distance(x,y,cx,cy,half):
    return math.hypot(max(abs(x-cx)-half,0),max(abs(y-cy)-half,0))

def clearances(poses):
    """Surface-to-surface distance in metres; negative means envelope overlap."""
    if len(poses)<2:raise ValueError("At least two observed robot poses required")
    if any(not all(math.isfinite(v) for v in p) for p in poses):raise ValueError("Non-finite pose")
    robot=min(math.hypot(p[0]-q[0],p[1]-q[1])-2*FOOTPRINT for i,p in enumerate(poses) for q in poses[i+1:])
    wall=min(min(p[0],WIDTH-p[0],p[1],HEIGHT-p[1])-FOOTPRINT for p in poses)
    shelf=min(point_rectangle_distance(p[0],p[1],x+.5,y+.5,SHELF_HALF)-FOOTPRINT for p in poses for x,y in WALLS)
    return {"robot":robot,"wall":wall,"shelf":shelf}

def require_clearance(poses):
    distances=clearances(poses)
    if min(distances.values())<MIN_CLEARANCE:
        raise AssertionError(f"Clearance violation: {distances}")
    return distances
