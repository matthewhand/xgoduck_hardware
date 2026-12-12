"""Replay right-side recovery with the printed runner mass and segmented ground contacts."""
from pathlib import Path
import json
import runpy
import sys
import numpy as np

HERE=Path(__file__).resolve().parent
TAIL=HERE.parent
RUNTIME=TAIL.parents[2]/'xgoduck_runtime_arduino'
PROFILE=HERE/'runner-profile.json'

def profile(build=None):
    from scipy.spatial import ConvexHull
    build = build or runpy.run_path(str(HERE/'cover.py'))['build']
    cover,_,_,_,runners,*_=build()
    add=runners-cover
    props=runpy.run_path(str(TAIL/'tail_physics.py'))
    triangles=props['trunk'](props['triangles'](add))
    mass,com,I=props['mass_properties'](triangles,np.full(len(triangles),1200.))
    hulls=[]
    for sign in [-1,1]:
        for left in np.arange(30,74,4):
            section=add.trim_by_plane((sign,0,0),left).trim_by_plane((-sign,0,0),-left-4)
            for piece in section.decompose():
                if piece.volume()<.001:continue
                pts=props['trunk'](piece.to_mesh().vert_properties[:,:3])
                hulls.append(pts[ConvexHull(pts).vertices].round(8).tolist())
    return dict(mass_kg=mass,com_m=com.tolist(),inertia=I.tolist(),hulls_m=hulls)

def add_guard(spec, source):
    import mujoco as mj

    body = spec.body('tail_mount').add_body(name='printed_runners')
    body.explicitinertial = True
    body.mass = source['mass_kg']
    body.ipos = source['com_m']
    body.fullinertia = np.asarray(source['inertia'])[[0, 1, 2, 0, 0, 1], [0, 1, 2, 1, 2, 2]]
    for i, hull in enumerate(source['hulls_m']):
        name = f'printed_runner_{i}'
        spec.add_mesh(name=name, uservert=np.ravel(hull))
        body.add_geom(name=name, type=mj.mjtGeom.mjGEOM_MESH, meshname=name,
                      contype=1, conaffinity=0, friction=[.8, .005, .0001], group=1)


def trial(source=None, *, side='right', angle_deg=90, pitch_deg=12, sample=None):
    source=source or json.loads(PROFILE.read_text())
    rails=TAIL.parent/'v5-slide-on-backpack'/'removable-rails'
    sys.path.insert(0,str(rails))
    from receiver_physics import exchange_installed_rails
    runner=runpy.run_path(str(TAIL/'recovery-shapes.py'))
    checks=runpy.run_path(str(RUNTIME/'tools/check-duck-hardware.py'))
    def cfg(spec):
        runner['build'](spec,length_mm=167,width_factor=.90)
        exchange_installed_rails(spec)
        add_guard(spec, source)
    base=runner['POSTURE']['simulation'](checks['WalkSimulation'],167,pitch_deg,-48,-65,True,.45,
                                         build_attachment=cfg,transition_after_recovery=side != 'walk')
    class AngledStart(base):
        def tick(self):
            if self.data.time == 0. and side in checks['FALLS'] and angle_deg != 90:
                axis = np.asarray(checks['FALLS'][side], dtype=float)
                self.mj.mju_axisAngle2Quat(self.data.qpos[self.root + 3:self.root + 7], axis, np.deg2rad(angle_deg))
            result = super().tick()
            if sample is not None and round(self.data.time/.02) % 2 == 0:
                sample(self)
            return result

    simulations = []
    def create(*args, **kwargs):
        sim = AngledStart(*args, **kwargs)
        simulations.append(sim)
        return sim

    result=checks['run_case'](side,[],{},simulation_factory=create)
    result['passed']=bool(checks['passes'](side,result,result))
    if result['recovered_s'] is not None or side == 'walk':
        start = result['recovered_s'] + 3. if side != 'walk' else 5.
        settled = [row[1] for row in simulations[0].metrics if row[0] >= start]
        result['mean_forward_lean_deg'] = round(float(np.mean(settled)),2) if settled else None
    return result

if __name__=='__main__':
    if sys.argv[1:] == ['profile']:
        PROFILE.write_text(json.dumps(profile(),separators=(',',':'))+'\n')
    elif sys.argv[1:] == ['trial']:
        result=trial()
        (HERE/'right-recovery.json').write_text(json.dumps(result,indent=2)+'\n')
        print(result)
    else:raise SystemExit('Choose profile or trial')
