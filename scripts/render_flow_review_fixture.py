"""Render the synthetic Phase 4 regression GLB, NOT the released aircraft.

Requires Pillow and numpy. Runs the real flow builder, reopens the GLB and
samples its position, rotation and scale channels using a software projection.
No native CAD or WebGL prerequisite. Usage: python -m scripts.render_flow_review_fixture OUT
"""
from pathlib import Path
import json
import math
import struct
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from scripts.test_bake_web_motion import c172p_flow_fixture, bwm, wsf

W, H = 980, 660
FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")
def font(size, bold=False):
    try:
        return ImageFont.truetype(str(FONT_DIR / ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf")), size)
    except OSError:
        return ImageFont.load_default()

def read_glb(data):
    size = struct.unpack_from("<I", data, 12)[0]
    return json.loads(data[20:20+size]), data[28+size:]

def accessor(doc, binary, idx):
    a = doc["accessors"][idx]
    v = doc["bufferViews"][a["bufferView"]]
    width = {"SCALAR":1, "VEC3":3, "VEC4":4}[a["type"]]
    return np.frombuffer(binary, dtype="<f4", offset=v.get("byteOffset",0)+a.get("byteOffset",0),
                         count=a["count"]*width).reshape((-1,width)).copy()

def orient(q, vertices):
    v, w = q[:3], q[3]
    return vertices + 2*np.cross(v, np.cross(v, vertices) + w*vertices)

def sample(times, values, t, rotation=False):
    if t <= times[0]: return values[0]
    if t >= times[-1]: return values[-1]
    i = np.searchsorted(times,t)-1
    u = (t-times[i])/(times[i+1]-times[i])
    a,b = values[i],values[i+1]
    if rotation and np.dot(a,b)<0: b=-b
    v=(1-u)*a+u*b
    return v/np.linalg.norm(v) if rotation else v

def main(out):
    out.mkdir(parents=True, exist_ok=True)
    bake=c172p_flow_fixture()
    builder=wsf.SystemFlowBuilder(bake)
    builder.build_starting_and_charging()
    builder.build_cooling(wsf.c172p_cooling_routes(bake))
    builder.finalize_systems()
    raw=bwm.pack_glb(bake.doc,bake.binary)
    (out/"MEDIS_Phase4_synthetic_review.glb").write_bytes(raw)
    doc,binary=read_glb(raw)
    specs={s["id"]:s for s in builder.systems}
    nodes=doc["nodes"]
    triangles=[accessor(doc,binary,m["primitives"][0]["attributes"]["POSITION"]).reshape((-1,3,3)) for m in doc["meshes"]]
    palette={"starting-system":("#8651cb","STARTING","Terminal current  •  Pinion torque  •  Ring drive",
                 "Purple = electrical cue   |   Cyan = mechanical torque"),
             "electrical-charging":("#b88b13","CHARGING","Mechanical pulley input  •  Electrical output terminal",
                 "Cyan = mechanical drive   |   Gold = charging current"),
             "cooling-airflow":("#167a9b","COOLING AIRFLOW","Nose inlets  •  Upper plenum  •  Cylinder fins  •  8406R  •  Exit",
                 "Cyan = incoming air   |   Amber = qualitative heat pickup")}
    labels={"starting-system":[("Starter motor","MZ_6222_motor_can"),("Starter ring","StarterRing__72566_149_tooth_visual_ring"),("Pinion","MZ_6222_sliding_pinion_study")],
            "electrical-charging":[("Alternator","C172P_28V_alternator_stator_band"),("Drive pulley","C172P_28V_alternator_v_belt_pulley_study"),("Output stud","C172P_28V_alternator_output_stud")],
            "cooling-airflow":[("Nose inlets","Cowl__0552019-6_Upper_Nose_Cap_Inlet_Lip_RH"),("Cylinder heads","Cylinder_3__cast_head_LW-12416"),("8406R oil cooler","Baffle__8406R_Stewart_Warner_Oil_Cooler"),("Lower exit","Cowl__0552210-1_Lower_Cowl_Cooling_Exit_Lip")]}
    node_names={n["name"]:i for i,n in enumerate(nodes)}
    contact=[]
    for clip in doc["animations"]:
        cid=clip["name"]
        accent,title,subtitle,legend=palette[cid]
        keep=set(specs[cid]["componentIds"])
        channels={}
        for ch in clip["channels"]:
            target=ch["target"]; sampler=clip["samplers"][ch["sampler"]]
            channels[target["node"],target["path"]]=(accessor(doc,binary,sampler["input"]).ravel(),accessor(doc,binary,sampler["output"]))
        # Different camera for the engine's starter side vs alternator side.
        view=np.array([.75,.55,-1 if cid=="starting-system" else 1.])
        view/=np.linalg.norm(view)
        right=np.cross([0.,1.,0.],view);right/=np.linalg.norm(right)
        up=np.cross(view,right)
        center=np.array([-.26,-.09,0.]) if cid=="cooling-airflow" else np.array([-.055,-.045,-.08 if cid=="starting-system" else .10])
        zoom=635 if cid=="cooling-airflow" else 910
        def project(points):
            d=points-center
            return np.stack((W*.5+zoom*(d@right), H*.49-zoom*(d@up),d@view),axis=-1)
        def render(t):
            im=Image.new("RGB",(W,H),"#f5f7f8"); draw=ImageDraw.Draw(im,"RGBA")
            faces=[]; overlay=[]
            for i,node in enumerate(nodes):
                owner=node.get("extras",{}).get("motion_helper")
                if owner and owner!=cid:continue
                def transform(path, default):
                    if (i,path) in channels:
                        ts,vs=channels[i,path];return sample(ts,vs,t,path=="rotation")
                    return np.array(node.get(path,default),dtype=float)
                pos=transform("translation",[0,0,0]); scale=transform("scale",[1,1,1])
                if np.max(np.abs(scale))<1e-5:continue
                q=transform("rotation",[0,0,0,1])
                tris=orient(q,triangles[node["mesh"]]*scale)+pos
                projected=project(tris)
                if owner:
                    mat=doc["meshes"][node["mesh"]]["primitives"][0]["material"]
                    col=doc["materials"][mat]["pbrMetallicRoughness"]["baseColorFactor"]
                    rgba=tuple(round(v*255) for v in col)
                else:
                    rgba=(115,143,159,205) if node["name"] in keep else (160,177,185,42)
                for tri,p in zip(tris,projected):
                    if not owner:
                        normal=np.cross(tri[1]-tri[0],tri[2]-tri[0]); norm=np.linalg.norm(normal)
                        shade=.76+.24*abs(normal@view)/norm if norm else .85
                        color=tuple(int(c*shade) for c in rgba[:3])+(rgba[3],)
                    else: color=rgba
                    (overlay if owner else faces).append((p[:,2].mean(),[tuple(v) for v in p[:,:2]],color))
            for seq in (faces,overlay):
                for _,poly,color in sorted(seq,key=lambda row:row[0]):draw.polygon(poly,fill=color)
            # Outside labels with short leaders, kept away from the primary path.
            for k,(label,n) in enumerate(labels[cid]):
                p=project(np.array(nodes[node_names[n]]["translation"]))[:2]
                x=38 if k%2==0 else W-235; y=164+(k//2)*325
                draw.line([(int(p[0]),int(p[1])),(x+85,y+15)],fill="#637785",width=1)
                draw.ellipse((p[0]-3,p[1]-3,p[0]+3,p[1]+3),fill=accent)
                draw.rounded_rectangle((x-8,y-6,x+184,y+27),6,fill="#ffffff")
                draw.text((x,y),label,font=font(16,True),fill="#233b4b")
            draw.rectangle((0,0,W,131),fill="#f5f7f8")
            draw.rounded_rectangle((25,18,W-25,124),14,fill="#ffffff")
            draw.text((45,33),title,font=font(31,True),fill="#142d3e")
            draw.text((45,77),subtitle,font=font(18),fill="#495965")
            draw.text((W-225,34),"SYNTHETIC FIXTURE",font=font(14,True),fill=accent)
            draw.rounded_rectangle((25,H-92,W-25,H-20),12,fill="#ffffff")
            draw.text((42,H-79),legend,font=font(17,True),fill=accent)
            draw.text((42,H-52),"Direction and sequence only — simplified envelopes, not CAD / CFD clearance verification.",font=font(15),fill="#546976")
            draw.text((W-110,H-54),f"{t:0.1f} / 8s",font=font(14),fill="#546976")
            return im
        frames=[render(t) for t in np.linspace(0,7.75,32)]
        frames[0].save(out/f"MEDIS_Phase4_{cid}.gif",save_all=True,append_images=frames[1:],duration=250,loop=0,optimize=True)
        contact.append(render(2.9 if cid=="starting-system" else 3.8))
    sheet=Image.new("RGB",(W,H*len(contact)),"white")
    for i,im in enumerate(contact):sheet.paste(im,(0,i*H))
    sheet.save(out/"MEDIS_Phase4_visual_review.png")

if __name__=="__main__":
    main(Path(sys.argv[1]))
