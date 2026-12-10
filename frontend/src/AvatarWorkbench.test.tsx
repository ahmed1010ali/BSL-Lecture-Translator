import { useEffect } from 'react';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { expect, it, vi } from 'vitest';
import AvatarWorkbench from './AvatarWorkbench';
import type { RigControls, RigInspection } from './AvatarCanvas';

const boundary = vi.hoisted(() => ({ controls: {} as RigControls }));
vi.mock('./AvatarCanvas', () => ({ default: (props: {url?:string; controls:RigControls; onReady?:(n:number)=>void; onInspect?:(v:RigInspection)=>void}) => {
  boundary.controls = props.controls;
  useEffect(() => { const id=setTimeout(()=>{props.onReady?.(5);props.onInspect?.({seconds:0,duration:5,
    bones:[{name:'index_01_l',parent:'hand_l',quaternion:[0,0,0,1],position:[.1,.6,0]}],
    faces:[{name:'smile',value:.4}],warnings:[]});},1);return ()=>clearTimeout(id);}, [props.url]);
  return <div>Mocked WebGL boundary; no rendering claimed</div>;
}}));
const avatar = {id:1,glb_url:'/real.glb',preview_url:'/real.mp4',exercises:[
  {key:'head',url:'/head.glb',duration_seconds:5,fps:12,document_url:'/head-motion.json'}],
  manifest:{rig_source:{height_metres:1.8,bone_mapping:{left_index_1:'index_01_l'},control_axes:{left_index_1:[1,0,0]},facial_controls:['smile']},
    rig_validation:{valid:true,mapped_required_count:42,required_joint_count:42,errors:[]}}};
const settings = {background:'#303845',light:2,scale:1,camera:1.5};

it('wires actual finger, facial and skeleton controls through to the canvas', async()=>{
  render(<AvatarWorkbench avatar={avatar} settings={settings} setSettings={vi.fn()} />);
  expect(await screen.findByText(/42\/42 required joints mapped/)).toBeVisible();
  await waitFor(()=>expect(screen.getByLabelText('Finger flexion')).toBeEnabled());
  fireEvent.change(screen.getByLabelText('Finger flexion'),{target:{value:'60'}});
  expect(boundary.controls.boneOverrides?.index_01_l.angle).toBeCloseTo(Math.PI/3);
  expect(screen.getByLabelText('smile')).toHaveValue('0.4');
  fireEvent.change(screen.getByLabelText('smile'),{target:{value:'0.8'}});
  expect(boundary.controls.faceOverrides?.smile).toBe(.8);
  fireEvent.click(screen.getByLabelText('Actual skeleton overlay'));
  expect(boundary.controls.skeleton).toBe(true);
  fireEvent.click(screen.getByRole('button',{name:'Reset manual overrides'}));
  expect(boundary.controls.boneOverrides).toEqual({});
});

it('loads actual fixture data and steps using the selected sequence frame rate', async()=>{
  vi.stubGlobal('fetch',vi.fn(async()=>({ok:true,json:async()=>({frames:[{seconds:0,source:{left_wrist:[.1,-.1,.7],right_wrist:[-.1,-.1,.6],finger_flexion:{left_index_1:.3},face:{smile:.4}}}]})})));
  render(<AvatarWorkbench avatar={avatar} settings={settings} setSettings={vi.fn()} />);
  fireEvent.change(screen.getByLabelText('Calibration sequence'),{target:{value:'head'}});
  fireEvent.click(screen.getByRole('button',{name:/Show source/}));
  expect(await screen.findByLabelText('Actual source wrist target positions, front projection')).toBeVisible();
  expect(fetch).toHaveBeenCalledWith('/head-motion.json',expect.anything());
  fireEvent.click(screen.getByRole('button',{name:'Next frame'}));
  await waitFor(()=>expect(Number((screen.getByLabelText('Calibration timeline') as HTMLInputElement).value)).toBeCloseTo(1/12));
  expect(screen.getAllByText(/no offline video was rendered/).length).toBeGreaterThan(0);
});
