import json,uuid,zlib,struct,base64,math
def png(w,h,px):
    raw=b''.join(b'\x00'+bytes([c for x in range(w) for c in px(x,y)]) for y in range(h))
    ch=lambda t,d:struct.pack('>I',len(d))+t+d+struct.pack('>I',zlib.crc32(t+d)&0xffffffff)
    return 'data:image/png;base64,'+base64.b64encode(b'\x89PNG\r\n\x1a\n'+ch(b'IHDR',struct.pack('>IIBBBBB',w,h,8,6,0,0,0))+ch(b'IDAT',zlib.compress(raw))+ch(b'IEND',b'')).decode()
W=(255,255,255,255);T=(0,0,0,0)
def ring(x,y,n=32):
    d=math.hypot(x-n/2+.5,y-n/2+.5)
    if 13<=d<=15.5: return W
    if 9<=d<=10.2: return (230,230,230,255)
    a=math.atan2(y-n/2+.5,x-n/2+.5)
    if 10.2<d<13 and abs(math.sin(a*4))<.18: return (210,210,210,255)
    # 별 모양 선
    for k in range(6):
        t=k*math.pi/3
        if d<9 and abs((x-n/2+.5)*math.sin(t)-(y-n/2+.5)*math.cos(t))<.6 and d>2: return (200,200,200,220)
    return T
def solid(x,y): return W if 0<x<15 and 0<y<15 else (220,220,220,255)
def crescent(x,y):
    d1=math.hypot(x-16,y-17); d2=math.hypot(x-16,y-21)
    return W if d1<15.5 and d2>14 and y<16 else T
def star(x,y):
    dx,dy=abs(x-7.5),abs(y-7.5)
    return W if (dx<1.2 or dy<1.2 or abs(dx-dy)<1) and max(dx,dy)<7.5 else T
U=lambda:str(uuid.uuid4())
def cube(name,f,t,o,tex,uvs):
    faces={}
    for fn in ['north','east','south','west','up','down']:
        faces[fn]={'uv':uvs.get(fn,uvs.get('side',[0,0,1,1])),'texture':tex}
    return {'name':name,'box_uv':False,'rescale':False,'locked':False,'render_order':'default','allow_mirror_modeling':True,'from':f,'to':t,'autouv':0,'color':0,'origin':o,'faces':faces,'type':'cube','uuid':U()}
def kf(ch,t,x,y,z,i='linear'):
    return {'channel':ch,'data_points':[{'x':x,'y':y,'z':z}],'uuid':U(),'time':t,'color':-1,'interpolation':i}
def model(name,tw,th,texfn,bones,anims):
    tid=U()
    els=[];outl=[]
    for b in bones:
        b['uuid']=U()
        for c in b['cubes']: els.append(c)
        outl.append({'name':b['name'],'origin':b['origin'],'color':0,'uuid':b['uuid'],'export':True,'mirror_uv':False,'isOpen':True,'locked':False,'visibility':True,'autouv':0,'children':[c['uuid'] for c in b['cubes']]})
    A=[]
    for an in anims:
        anim={'uuid':U(),'name':an['name'],'loop':an.get('loop','once'),'override':False,'length':an['len'],'snapping':20,'selected':False,'anim_time_update':'','blend_weight':'','start_delay':'','loop_delay':'','animators':{}}
        for bn,kfs in an['bones'].items():
            b=next(x for x in bones if x['name']==bn)
            anim['animators'][b['uuid']]={'name':bn,'type':'bone','keyframes':kfs}
        A.append(anim)
    return {'meta':{'format_version':'4.10','model_format':'free','box_uv':False},'name':name,'model_identifier':'','visible_box':[1,1,0],'variable_placeholders':'','variable_placeholder_buttons':[],'timeline_setups':[],'unhandled_root_fields':{},
            'resolution':{'width':tw,'height':th},'elements':els,'outliner':outl,
            'textures':[{'path':'','name':name+'.png','folder':'','namespace':'','id':'0','group':'','width':tw,'height':th,'uv_width':tw,'uv_height':th,'particle':False,'use_as_default':False,'layers_enabled':False,'sync_to_project':'','render_mode':'emissive','render_sides':'auto','frame_time':1,'frame_order_type':'loop','frame_order':'','frame_interpolate':False,'visible':True,'internal':True,'saved':True,'uuid':tid,'source':png(tw,th,texfn)}],
            'animations':A}
plate=lambda n,w,d:cube(n,[-w/2,0,-d/2],[w/2,0.2,d/2],[0,0,0],0,{'up':[0,0,32,32 if d==w else 16],'down':[0,0,32,32 if d==w else 16],'side':[0,0,1,1]})
box=lambda n,s,y=0:cube(n,[-s/2,y,-s/2],[s/2,y+s,s/2],[0,y+s/2,0],0,{'side':[0,0,16,16],'up':[0,0,16,16],'down':[0,0,16,16]})
out={}
out['vfx_magic_circle']=model('vfx_magic_circle',32,32,ring,[{'name':'circle','origin':[0,0,0],'cubes':[plate('c',32,32)]}],
  [{'name':'spin','loop':'loop','len':2,'bones':{'circle':[kf('rotation',0,0,0,0),kf('rotation',1,0,-180,0),kf('rotation',2,0,-360,0)]}}])
out['vfx_charge_orb']=model('vfx_charge_orb',16,16,solid,[{'name':'orb','origin':[0,0,0],'cubes':[cube('o',[-16,-16,-16],[16,16,16],[0,0,0],0,{'side':[0,0,16,16],'up':[0,0,16,16],'down':[0,0,16,16]})]}],
  [{'name':'charge','loop':'hold','len':.8,'bones':{'orb':[kf('scale',0,.2,.2,.2),kf('scale',.8,1,1,1),kf('rotation',0,0,0,0),kf('rotation',.8,45,90,45)]}}])
out['vfx_fireball']=model('vfx_fireball',16,16,solid,[{'name':'ball','origin':[0,0,0],'cubes':[cube('b',[-16,-16,-16],[16,16,16],[0,0,0],0,{'side':[0,0,16,16],'up':[0,0,16,16],'down':[0,0,16,16]})]}],[])
out['vfx_void_orb']=model('vfx_void_orb',16,16,solid,[{'name':'orb','origin':[0,0,0],'cubes':[cube('b',[-16,-16,-16],[16,16,16],[0,0,0],0,{'side':[0,0,16,16],'up':[0,0,16,16],'down':[0,0,16,16]})]}],[])
for nm,st,ln,s0,s1 in [('vfx_explosion','burst',.7,.2,1),('vfx_frost_wave','expand',.8,.1,1)]:
    out[nm]=model(nm,32,32,ring,[{'name':'ring','origin':[0,0,0],'cubes':[plate('r',32,32)]}],
      [{'name':st,'len':ln,'bones':{'ring':[kf('scale',0,s0,1,s0),kf('scale',ln*.8,s1,1,s1),kf('scale',ln,0,0,0)]}}])
out['vfx_lightning_pillar']=model('vfx_lightning_pillar',16,16,solid,[{'name':'bolt','origin':[0,0,0],'cubes':[cube('b',[-8,0,-8],[8,48,8],[0,0,0],0,{'side':[0,0,16,16],'up':[0,0,16,16],'down':[0,0,16,16]})]}],
  [{'name':'strike','len':.8,'bones':{'bolt':[kf('scale',0,1,0,1),kf('scale',.15,1.4,1,1.4),kf('scale',.8,0,1,0)]}}])
out['vfx_slash']=model('vfx_slash',32,16,crescent,[{'name':'slash','origin':[0,0,0],'cubes':[plate('s',32,16)]}],
  [{'name':'slash','len':.5,'bones':{'slash':[kf('rotation',0,0,60,0),kf('rotation',.3,0,-60,0),kf('scale',0,.6,1,.6),kf('scale',.3,1,1,1),kf('scale',.5,0,0,0)]}}])
out['vfx_hit_spark']=model('vfx_hit_spark',16,16,star,[{'name':'spark','origin':[0,0,0],'cubes':[cube('s',[-13.5,-13.5,0],[13.5,13.5,0.2],[0,0,0],0,{'north':[0,0,16,16],'south':[0,0,16,16],'side':[0,0,1,1]})]}],
  [{'name':'hit','len':.4,'bones':{'spark':[kf('scale',0,.3,.3,.3),kf('scale',.15,1.4,1.4,1.4),kf('scale',.4,0,0,0),kf('rotation',0,0,0,0),kf('rotation',.4,0,0,90)]}}])
out['vfx_ice_spike']=model('vfx_ice_spike',16,16,solid,[{'name':'spike','origin':[0,0,0],'cubes':[cube('s',[-6,0,-6],[6,40,6],[0,0,0],0,{'side':[0,0,16,16],'up':[0,0,16,16],'down':[0,0,16,16]})]}],
  [{'name':'rise','loop':'hold','len':.25,'bones':{'spike':[kf('position',0,0,-40,0),kf('position',.25,0,0,0)]}}])
out['vfx_void_burst']=model('vfx_void_burst',16,16,solid,[{'name':'shell','origin':[0,0,0],'cubes':[cube('s',[-16,-16,-16],[16,16,16],[0,0,0],0,{'side':[0,0,16,16],'up':[0,0,16,16],'down':[0,0,16,16]})]}],
  [{'name':'burst','len':1,'bones':{'shell':[kf('scale',0,.2,.2,.2),kf('scale',.5,1.5,1.5,1.5),kf('scale',1,0,0,0),kf('rotation',0,0,0,0),kf('rotation',1,0,180,0)]}}])
for k,v in out.items(): open(f'../server/plugins/BetterModel/models/{k}.bbmodel','w').write(json.dumps(v))
print(len(out))
