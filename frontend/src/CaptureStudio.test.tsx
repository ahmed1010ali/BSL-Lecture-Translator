import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, expect, it, vi } from 'vitest';
import CaptureStudio, { CaptureOverlay } from './CaptureStudio';
vi.mock('./AvatarCanvas',()=>({default:()=> <div>Actual GLB viewer boundary</div>}));
const outputs={raw:'/raw.json',filtered:'/filtered.json',avatar:'/avatar.glb','raw-avatar':'/raw-avatar.glb',comparison:'/comparison.mp4'};
const frame=(time_ms:number)=>({time_ms,body:{image:Array.from({length:33},(_,i)=>[i/33,.5,0]),world:null},left_hand:null,right_hand:null,face:null});
const session={id:'one',title:'Private unit fixture',status:'complete',source_url:'/source.mp4',outputs,options:{},diagnostics:{warnings:['left_hand_missing_or_occluded']},error_code:''};
const fetchMock=vi.fn();
beforeEach(()=>{
  vi.spyOn(HTMLMediaElement.prototype,'pause').mockImplementation(()=>{});
  vi.stubGlobal('fetch',fetchMock);
  fetchMock.mockReset();
  fetchMock.mockImplementation(async(url:string)=>({ok:true,json:async()=>url==='/api/studio/session/'?{authenticated:true,csrf_token:'unit-csrf'}:
    url==='/api/studio/overview/'?{avatars:[{id:5,name:'Approved educator',manifest:{profile_version:'phase31'}}]}:
    url==='/raw.json'||url==='/filtered.json'?{schema:'local-capture/1',origin:'synthetic_test',validated_bsl:false,frames:[frame(0),frame(41.667)]}:
    {sessions:[session]}}));
});
it('does not fabricate captured motion when no authorised recording exists',async()=>{
  fetchMock.mockImplementation(async(url:string)=>({ok:true,json:async()=>url==='/api/studio/session/'?{authenticated:false,csrf_token:'csrf'}:url==='/api/studio/overview/'?{avatars:[]}:{sessions:[]}}));
  render(<CaptureStudio/>);
  expect(await screen.findByText(/Human-motion acceptance is pending/)).toBeInTheDocument();
  expect(screen.getByLabelText('Authorised capture recording')).toBeDisabled();
  expect(screen.queryByText('Actual GLB viewer boundary')).not.toBeInTheDocument();
});
it('loads actual selected outputs, frame steps and queues the configured filter',async()=>{
  render(<CaptureStudio/>);
  fireEvent.change(await screen.findByLabelText('Session'),{target:{value:'one'}});
  await screen.findByText('Actual GLB viewer boundary');
  await waitFor(()=>expect(screen.getByText('Next frame')).toBeEnabled());
  fireEvent.click(screen.getByText('Next frame'));
  expect(screen.getByText('0.042s')).toBeInTheDocument();
  fireEvent.change(screen.getByLabelText('beta'),{target:{value:'1.2'}});
  fireEvent.click(screen.getByText('Extract and retarget locally'));
  await waitFor(()=>expect(fetchMock).toHaveBeenCalledWith('/api/studio/capture/one/',expect.objectContaining({method:'POST',body:expect.stringContaining('"beta":1.2')})));
  expect(screen.getByText(/left_hand_missing_or_occluded/)).toBeInTheDocument();
  expect(screen.getByText('Export raw (permission checked)')).toHaveAttribute('href','/raw.json?download=1');
});
it('fits the normalised overlay to portrait video without inventing absent hands',()=>{
  const {container}=render(<CaptureOverlay frame={frame(0)}/>);
  expect(container.querySelector('svg')).toHaveAttribute('preserveAspectRatio','none');
  expect(container.querySelectorAll('circle')).toHaveLength(33);
});
