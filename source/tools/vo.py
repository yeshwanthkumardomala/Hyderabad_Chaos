import subprocess,json,os,base64,wave
from lines import L
from piper import PiperVoice,SynthesisConfig
V={k:PiperVoice.load(f'pv/{k}.onnx') for k in('venkatesh','padmavathi')}
S={'auto':('venkatesh',[.93,1.0,1.08],.84),'car':('venkatesh',[1.05,.97],.86),'bike':('venkatesh',[1.12,1.05],.82),'man':('venkatesh',[1.0,.9],.86),'woman':('padmavathi',[1.0,.92,1.06],.88),'police':('venkatesh',[.86],.92),'pasha':('venkatesh',[.88],.95),'metro':('padmavathi',[1.0],1.0),'hero':('venkatesh',[1.08],.9),'heroine':('padmavathi',[1.04],.9)}
o={};tot=0;cnt={}
for i,w,raw,t,s in L:
    v,ps,sp=S[w];n=cnt.get(w,0);cnt[w]=n+1;p=ps[n%len(ps)]
    with wave.open('vo/t.wav','wb') as f: V[v].synthesize_wav(t,f,syn_config=SynthesisConfig(length_scale=sp*p,noise_scale=.8,noise_w_scale=.9))
    sr=V[v].config.sample_rate
    subprocess.run(['ffmpeg','-v','error','-y','-i','vo/t.wav','-af',f'asetrate={int(sr*p)},aresample=24000,highpass=f=110,equalizer=f=2600:t=q:w=1:g=5,acompressor=threshold=-20dB:ratio=5:attack=4:release=90,volume=7dB,alimiter=limit=.93,silenceremove=start_periods=1:start_threshold=-45dB','-ac','1','-b:a','48k',f'vo/{i}.mp3'])
    b=open(f'vo/{i}.mp3','rb').read();tot+=len(b);o[i]=dict(w=w,r=raw,s=s,a=base64.b64encode(b).decode())
json.dump(o,open('vo/v.json','w'),ensure_ascii=False);print(len(o),tot>>10,'KB')
