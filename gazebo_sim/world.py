"""Generate the self-contained warehouse SDF and its matching planner grid."""
from pathlib import Path
from xml.etree import ElementTree as ET
from planner import Grid

WIDTH, HEIGHT = 8, 6
WALLS = ((1,4),(2,4),(3,4),(5,1),(5,2),(5,3))
STARTS = ((0,1),(2,0))
GOALS = ((4,1),(2,3))
RADIUS = .20  # chassis radius, metres
FOOTPRINT = .25  # conservative radius including wheels and caster
WHEEL_RADIUS = .08
WHEEL_SEPARATION = .34
CELL = 1.0
MIN_CLEARANCE = .10
POSITION_TOLERANCE = .065
SHELF_HALF = .45

def grid():
    return Grid(WIDTH,HEIGHT,frozenset(WALLS))

def add(parent,tag,value=None,**attrs):
    el=ET.SubElement(parent,tag,attrs)
    if value is not None:el.text=str(value)
    return el

def pose(parent,x,y,z=0,r=0,p=0,a=0):
    add(parent,"pose",f"{x} {y} {z} {r} {p} {a}")

def plugin(parent,kind,cls):
    return add(parent,"plugin",filename=f"gz-sim-{kind}-system",name=f"gz::sim::systems::{cls}")

def inertia(link,m,ix,iy,iz):
    obj=add(link,"inertial");add(obj,"mass",m);i=add(obj,"inertia")
    for name,value in (("ixx",ix),("iyy",iy),("izz",iz),("ixy",0),("ixz",0),("iyz",0)):add(i,name,value)

def shape(link,kind,dimensions,color):
    for tag in ("collision","visual"):
        el=add(link,tag,name=tag);g=add(add(el,"geometry"),kind)
        for k,v in dimensions.items():add(g,k,v)
        if tag=="visual":
            mat=add(el,"material");add(mat,"ambient",color);add(mat,"diffuse",color)

def box(world,name,x,y,z,sx,sy,sz,color):
    model=add(world,"model",name=name);add(model,"static","true");pose(model,x,y,z)
    shape(add(model,"link",name="body"),"box",{"size":f"{sx} {sy} {sz}"},color)

def robot(world,i,cell,sensors=False):
    name=f"robot_{i}"
    m=add(world,"model",name=name,canonical_link="chassis")
    pose(m,cell[0]+.5,cell[1]+.5,.135)
    chassis=add(m,"link",name="chassis")
    inertia(chassis,3,.0336,.0336,.06)
    shape(chassis,"cylinder",{"radius":RADIUS,"length":.10},"0.20 0.55 0.85 1" if i==0 else "0.90 0.55 0.12 1")
    for side,y in (("left",WHEEL_SEPARATION/2),("right",-WHEEL_SEPARATION/2)):
        n=f"{side}_wheel";wheel=add(m,"link",name=n);pose(wheel,0,y,-.055,-1.57079632679)
        inertia(wheel,.25,.00044,.00044,.0008)
        shape(wheel,"cylinder",{"radius":WHEEL_RADIUS,"length":.035},"0.12 0.12 0.12 1")
        if sensors:
            # Rounded tread contact keeps the contact point at the axle's lateral centre.
            # Preserve wheel visual, mass, radius and conservative footprint.
            contact=wheel.find("collision/geometry")
            contact.remove(contact.find("cylinder"))
            add(add(contact,"sphere"),"radius",WHEEL_RADIUS)
        joint=add(m,"joint",name=f"{side}_joint",type="revolute")
        add(joint,"parent","chassis");add(joint,"child",n)
        axis=add(joint,"axis");add(axis,"xyz","0 1 0",expressed_in="__model__")
        lim=add(axis,"limit");add(lim,"lower",-1e16);add(lim,"upper",1e16)
    caster=add(m,"link",name="caster");pose(caster,-.15,0,-.10)
    inertia(caster,.10,.000049,.000049,.000049)
    shape(caster,"sphere",{"radius":.035},"0.18 0.18 0.18 1")
    joint=add(m,"joint",name="caster_joint",type="ball");add(joint,"parent","chassis");add(joint,"child","caster")
    dd=plugin(m,"diff-drive","DiffDrive")
    for k,v in (("left_joint","left_joint"),("right_joint","right_joint"),("wheel_separation",WHEEL_SEPARATION),
                ("wheel_radius",WHEEL_RADIUS),("topic",f"/model/{name}/cmd_vel"),
                ("odom_publish_frequency",50),("max_linear_velocity",.40),("min_linear_velocity",-.40),
                ("max_angular_velocity",1.5),("min_angular_velocity",-1.5)):
        add(dd,k,v)
    if sensors:
        add(dd,"frame_id",f"{name}/odom");add(dd,"child_frame_id",f"{name}/base_link")
        add(dd,"tf_topic","/tf")
        js=plugin(m,"joint-state-publisher","JointStatePublisher")
        add(js,"topic",f"/model/{name}/joint_state")
        add(js,"joint_name","left_joint");add(js,"joint_name","right_joint")
        laser=add(chassis,"sensor",name="lidar",type="gpu_lidar")
        pose(laser,0,0,.12)
        add(laser,"topic",f"/model/{name}/scan")
        add(laser,"always_on",1);add(laser,"update_rate",10);add(laser,"visualize","false")
        ray=add(laser,"ray");scan=add(ray,"scan");horizontal=add(scan,"horizontal")
        for k,v in (("samples",361),("resolution",1),("min_angle",-3.141592653589793),("max_angle",3.141592653589793)):add(horizontal,k,v)
        vertical=add(scan,"vertical")
        for k,v in (("samples",1),("resolution",1),("min_angle",0),("max_angle",0)):add(vertical,k,v)
        rng=add(ray,"range")
        for k,v in (("min",.08),("max",10),("resolution",.01)):add(rng,k,v)
        noise=add(ray,"noise");add(noise,"type","gaussian");add(noise,"mean",0);add(noise,"stddev",.01)
    pp=plugin(m,"pose-publisher","PosePublisher")
    for k,v in (("publish_link_pose","false"),("publish_model_pose","true"),("publish_nested_model_pose","false"),
                ("publish_visual_pose","false"),("publish_collision_pose","false"),
                ("publish_sensor_pose","false"),("use_pose_vector_msg","true"),("update_frequency",50)):
        add(pp,k,v)

def build_world(sensors=False):
    sdf=ET.Element("sdf",version="1.9");w=add(sdf,"world",name="warehouse")
    physics=add(w,"physics",name="1ms",type="ignored");add(physics,"max_step_size",.001);add(physics,"real_time_factor",1)
    for kind,cls in (("physics","Physics"),("user-commands","UserCommands"),("scene-broadcaster","SceneBroadcaster")):plugin(w,kind,cls)
    if sensors:add(plugin(w,"sensors","Sensors"),"render_engine","ogre2")
    light=add(w,"light",name="sun",type="directional");pose(light,4,3,10);add(light,"direction","-0.3 0.1 -0.9");add(light,"diffuse","0.9 0.9 0.9 1")
    box(w,"floor",WIDTH/2,HEIGHT/2,-.1,WIDTH+2,HEIGHT+2,.2,"0.45 0.48 0.52 1")
    for j,(x,y) in enumerate(WALLS):
        box(w,f"shelf_{j}",x+.5,y+.5,.6,.9,.9,1.2,"0.32 0.38 0.45 1")
    for name,x,y,sx,sy in (("west",-.1,3,.2,6.2),("east",8.1,3,.2,6.2),("south",4,-.1,8.2,.2),("north",4,6.1,8.2,.2)):
        box(w,name,x,y,.4,sx,sy,.8,"0.5 0.55 0.60 1")
    for i,s in enumerate(STARTS):robot(w,i,s,sensors)
    ET.indent(sdf)
    return ET.tostring(sdf,encoding="unicode",xml_declaration=True)+"\n"

if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser();p.add_argument("--output",default="warehouse.sdf")
    p.add_argument("--sensors",action="store_true")
    args=p.parse_args();Path(args.output).write_text(build_world(args.sensors))
