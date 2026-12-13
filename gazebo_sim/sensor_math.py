"""Independent planar transformations and scan-ray selection."""
import math

def wrap(x):return math.atan2(math.sin(x),math.cos(x))
def relative_pose(origin,pose):
    x,y=pose[0]-origin[0],pose[1]-origin[1]
    c,s=math.cos(origin[2]),math.sin(origin[2])
    return (c*x+s*y,-s*x+c*y,wrap(pose[2]-origin[2]))
def pose_error(a,b):
    return math.hypot(a[0]-b[0],a[1]-b[1]),abs(wrap(a[2]-b[2]))
def ray_index(angle_min,increment,length,target):
    if not math.isfinite(increment) or increment<=0 or length<1:
        raise ValueError("Invalid angular sampling")
    i=round((target-angle_min)/increment)
    if not 0<=i<length:raise ValueError("Target outside scan")
    return i
