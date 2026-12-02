// Native Figma scene renderer. Inject DATA and STATE before this source.
// Shapes remain editable; only individual vector icons use SVG import.
const createdNodeIds = [];
const refs = {};
const routes = [];
const components = {};
const variables = {};
const styles = {};
const FONT = STATE.font;
await Promise.all([figma.loadFontAsync({family:FONT,style:'Regular'}),figma.loadFontAsync({family:FONT,style:STATE.bold})]);
function track(n){createdNodeIds.push(n.id);return n;}
function rgb(hex){hex=hex.replace('#','');return {r:parseInt(hex.slice(0,2),16)/255,g:parseInt(hex.slice(2,4),16)/255,b:parseInt(hex.slice(4,6),16)/255};}
function paint(hex){const p={type:'SOLID',color:rgb(hex)};return variables[hex]?figma.variables.setBoundVariableForPaint(p,'color',variables[hex]):p;}
async function textNode(s,parent){
  const n=track(figma.createText());parent.appendChild(n);
  n.fontName={family:FONT,style:s.bold?STATE.bold:'Regular'};
  const style=styles[s.size+'-'+!!s.bold];if(style)await n.setTextStyleIdAsync(style.id);
  n.fontSize=s.size;n.lineHeight={unit:'PIXELS',value:Math.round(s.size*1.45)};
  n.characters=s.text;n.textAutoResize='HEIGHT';n.resize(s.w,Math.max(s.h,1));
  n.fills=[paint(s.fill)];n.name=s.name;n.x=s.x;n.y=s.y;return n;
}
function vector(s,parent){
  const base=s.name.startsWith('Icon')?24:64;
  const svg='<svg xmlns="http://www.w3.org/2000/svg" width="'+s.w+'" height="'+s.h+'" viewBox="0 0 '+base+' '+base+'"><path d="'+s.d+'" fill="'+(s.fill||'none')+'" stroke="'+(s.stroke||'none')+'" stroke-width="'+s.sw+'" stroke-linecap="round" stroke-linejoin="round"/></svg>';
  const n=track(figma.createNodeFromSvg(svg));parent.appendChild(n);n.name=s.name;n.x=s.x;n.y=s.y;
  for(const child of n.findAll(()=>true)){
    createdNodeIds.push(child.id);
    if('fills' in child&&Array.isArray(child.fills)&&s.fill)child.fills=[paint(s.fill)];
    if('strokes' in child&&Array.isArray(child.strokes)&&child.strokes.length&&s.stroke)child.strokes=[paint(s.stroke)];
  }
  return n;
}
function shadow(){return [{type:'DROP_SHADOW',color:{r:.325,g:.384,b:.47,a:.14},offset:{x:0,y:6},radius:18,spread:0,visible:true,blendMode:'NORMAL'}];}
function route(n,s){if(s.target)routes.push({node:n,target:s.target,trigger:s.trigger||'ON_CLICK',timeout:s.timeout||0.3});}
async function build(s,parent,raw=false){
  if(s.type==='text')return textNode(s,parent);
  if(s.type==='path')return vector(s,parent);
  let n;
  if(s.type==='instance'){
    n=track(components[s.ref].createInstance());parent.appendChild(n);n.rescale(s.w/64);
  }else if(s.type==='frame'&&s.name.startsWith('Row /')&&!raw&&components.row){
    n=track(components.row.createInstance());parent.appendChild(n);
    const texts=s.children.filter(c=>c.type==='text');
    const props={};for(const key of Object.keys(n.componentProperties)){if(key.startsWith('Title#'))props[key]=texts[0].text;if(key.startsWith('Detail#'))props[key]=texts[1].text;}n.setProperties(props);
  }else if(s.type==='frame'&&s.name.startsWith('Camera pill /')&&!raw&&components['pill-'+s.name.split(' / ')[1]]){
    n=track(components['pill-'+s.name.split(' / ')[1]].createInstance());parent.appendChild(n);
    const mic=n.findOne(c=>c.name==='Voice button');if(mic)routes.push({node:mic,target:'voice-listen',trigger:'ON_CLICK'});
  }else if(s.type==='frame'&&s.button&&!raw&&components['button-'+(s.children[0].fill===DATA.tokens.ink?'primary':'secondary')]){
    const main=components['button-'+(s.children[0].fill===DATA.tokens.ink?'primary':'secondary')];
    n=track(main.createInstance());parent.appendChild(n);n.resize(s.w,s.h);
    const prop=Object.keys(n.componentProperties).find(k=>k.startsWith('Label#'));
    if(prop)n.setProperties({[prop]:s.children.find(c=>c.type==='text').text});
    // Text-only buttons keep a consistent center alignment across screens.
  }else if(s.type==='frame'){
    const isBadge=s.name.startsWith('Badge /')||s.name.startsWith('Tab /');
    n=track(s.component?figma.createComponent():isBadge?figma.createAutoLayout('HORIZONTAL'):figma.createFrame());
    parent.appendChild(n);n.resize(s.w,s.h);n.fills=s.fill?[paint(s.fill)]:[];n.clipsContent=false;
    if(s.component)n.description='Do AI Silver reusable expression. Editable vectors; used by camera dock and voice panels.';
    if(isBadge){
      const bg=s.children.find(c=>c.type==='rect');if(bg){n.fills=[paint(bg.fill)];n.cornerRadius=bg.r;}
      n.primaryAxisSizingMode='FIXED';n.counterAxisSizingMode='FIXED';n.primaryAxisAlignItems='CENTER';n.counterAxisAlignItems='CENTER';
      for(const child of s.children.filter(c=>c.type!=='rect')){const c=await build(child,n);if(c.type==='TEXT'){c.textAutoResize='WIDTH_AND_HEIGHT';}}
    }else{
      // Form label + input are a related vertical stack, not loose text layers.
      for(let i=0;i<s.children.length;i++){
        const a=s.children[i],b=s.children[i+1],c=s.children[i+2];
        if(a.type==='text'&&a.size===12&&b&&b.type==='rect'&&c&&c.type==='text'&&b.y===a.y+24&&b.w===a.w&&c.y===a.y+36){
          const stack=track(figma.createAutoLayout('VERTICAL'));n.appendChild(stack);stack.name='Field / '+a.text;stack.fills=[];stack.itemSpacing=7;stack.resize(a.w,24+b.h);stack.x=a.x;stack.y=a.y;stack.primaryAxisSizingMode='AUTO';stack.counterAxisSizingMode='FIXED';
          const label=await textNode({...a,x:0,y:0},stack);label.textAutoResize='HEIGHT';
          const input=track(figma.createAutoLayout('VERTICAL'));stack.appendChild(input);input.name='Input';input.resize(b.w,b.h);input.primaryAxisSizingMode='FIXED';input.counterAxisSizingMode='FIXED';input.paddingLeft=14;input.paddingRight=14;input.paddingTop=10;input.paddingBottom=10;input.fills=[paint(b.fill)];input.cornerRadius=b.r;
          await textNode({...c,x:0,y:0},input);i+=2;
        }else await build(a,n);
      }
    }
  }else{
    n=track(s.type==='ellipse'?figma.createEllipse():figma.createRectangle());parent.appendChild(n);n.resize(s.w,s.h);n.fills=[paint(s.fill)];
    if(s.type==='rect')n.cornerRadius=s.r||0;
    if(s.stroke)n.strokes=[paint(DATA.tokens[s.stroke]||s.stroke)];
    if(s.shadow)n.effects=shadow();
  }
  n.name=s.name;n.x=s.x;n.y=s.y;if(s.id)refs[s.id]=n;route(n,s);return n;
}

// Adapted from Figma's supplied createVariableCollection helper.
async function createVariableCollection(name,modeNames){
  const collection=figma.variables.createVariableCollection(name),modeIds={};
  collection.renameMode(collection.modes[0].modeId,modeNames[0]);modeIds[modeNames[0]]=collection.modes[0].modeId;
  for(let i=1;i<modeNames.length;i++)modeIds[modeNames[i]]=collection.addMode(modeNames[i]);
  return {collection,modeIds};
}

async function loadAssets(){
  for(const [key,id] of Object.entries(STATE.components||{}))components[key]=await figma.getNodeByIdAsync(id);
  for(const [hex,id] of Object.entries(STATE.variables||{}))variables[hex]=await figma.variables.getVariableByIdAsync(id);
  for(const [key,id] of Object.entries(STATE.styles||{}))styles[key]=await figma.getStyleByIdAsync(id);
}

async function foundations(page){
  const p=await createVariableCollection('Do AI / Primitives',['Value']);
  const sem=await createVariableCollection('Do AI / Silver',['Light']);
  const variableIds={};
  for(const [name,hex] of Object.entries(DATA.tokens)){
    const raw=figma.variables.createVariable('palette/'+name,p.collection,'COLOR');raw.scopes=[];raw.setValueForMode(p.modeIds.Value,rgb(hex));raw.setVariableCodeSyntax('WEB','var(--doai-'+name+')');
    const token=figma.variables.createVariable('color/'+name,sem.collection,'COLOR');token.scopes=['FRAME_FILL','SHAPE_FILL','TEXT_FILL','STROKE_COLOR'];token.setValueForMode(sem.modeIds.Light,{type:'VARIABLE_ALIAS',id:raw.id});token.setVariableCodeSyntax('WEB','var(--doai-'+name+')');variables[hex]=token;variableIds[hex]=token.id;
  }
  const styleIds={};
  for(const size of [10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,27,31,32,38,56,66])for(const bold of [false,true]){
    const style=figma.createTextStyle();style.name='Do AI / '+size+' / '+(bold?'Strong':'Regular');style.fontName={family:FONT,style:bold?STATE.bold:'Regular'};style.fontSize=size;style.lineHeight={unit:'PIXELS',value:Math.round(size*1.45)};styles[size+'-'+bold]=style;styleIds[size+'-'+bold]=style.id;
  }
  const assets=track(figma.createFrame());page.appendChild(assets);assets.name='Component workshop';assets.fills=[paint(DATA.tokens.bg)];assets.resize(1440,530);assets.x=160;assets.y=1620;assets.clipsContent=false;
  const comps={};let i=0;
  for(const [key,s] of Object.entries(DATA.components)){
    const comp=await build({...s,x:40+i*130,y:60},assets,true);components[key]=comp;comps[key]=comp.id;i++;
  }
  const variants=Object.values(components);variants.forEach(n=>n.name='State='+n.name.split(' / ')[1]);
  const set=track(figma.combineAsVariants(variants,assets));set.name='Avatar';set.fills=[];set.x=32;set.y=32;set.resize(700,128);set.children.forEach((n,j)=>{n.x=20+j*130;n.y=28;});
  for(const kind of ['primary','secondary']){
    const comp=track(figma.createComponent());assets.appendChild(comp);comp.name='Button / '+kind;comp.layoutMode='HORIZONTAL';comp.resize(242,44);comp.primaryAxisSizingMode='FIXED';comp.counterAxisSizingMode='FIXED';comp.primaryAxisAlignItems='CENTER';comp.counterAxisAlignItems='CENTER';comp.paddingLeft=14;comp.paddingRight=14;comp.cornerRadius=14;comp.fills=[paint(DATA.tokens[kind==='primary'?'ink':'white'])];comp.x=40+(kind==='primary'?0:282);comp.y=220;
    const prop=comp.addComponentProperty('Label','TEXT','Әрекет');const label=await textNode({name:'Label',text:'Әрекет',x:0,y:0,w:210,h:22,size:15,bold:true,fill:DATA.tokens[kind==='primary'?'white':'ink']},comp);label.textAutoResize='WIDTH_AND_HEIGHT';label.componentPropertyReferences={characters:prop};comp.description='Centered editable action. Label text property, fixed 44 px height, resize width for content.';components['button-'+kind]=comp;comps['button-'+kind]=comp.id;
  }
  assets.resize(1440,800);
  let px=40,py=340;
  for(const spec of DATA.pills){
    const frame=await build({...spec,x:px,y:py,target:null},assets,true);
    const comp=track(figma.createComponentFromNode(frame));comp.name=spec.name;comp.description='Camera dock state at actual pixel size. Drag and hover interactions are documented on the Motion page.';
    const key='pill-'+spec.name.split(' / ')[1];components[key]=comp;comps[key]=comp.id;px+=310;if(px>1100){px=40;py+=90;}
  }
  const row=track(figma.createComponent());assets.appendChild(row);row.name='Navigation row';row.layoutMode='HORIZONTAL';row.resize(496,68);row.primaryAxisSizingMode='FIXED';row.counterAxisSizingMode='FIXED';row.paddingLeft=18;row.paddingRight=18;row.itemSpacing=14;row.counterAxisAlignItems='CENTER';row.cornerRadius=16;row.fills=[paint(DATA.tokens.white)];row.x=780;row.y=60;
  const ic=vector({name:'Icon / chevron',d:'M9 6 L15 12 L9 18',w:22,h:22,x:0,y:0,stroke:DATA.tokens.muted,sw:1.8},row);
  const column=track(figma.createAutoLayout('VERTICAL'));row.appendChild(column);column.fills=[];column.itemSpacing=5;column.resize(424,44);column.primaryAxisSizingMode='AUTO';column.counterAxisSizingMode='FIXED';
  for(const [label,value,size,bold,color] of [['Title','Бөлім атауы',16,true,'ink'],['Detail','Қысқаша сипаттама',12,false,'muted']]){const key=row.addComponentProperty(label,'TEXT',value);const text=await textNode({name:label,text:value,x:0,y:0,w:424,h:22,size,bold,fill:DATA.tokens[color]},column);text.componentPropertyReferences={characters:key};}
  row.description='Auto-layout navigation/task row. Editable Title and Detail properties.';components.row=row;comps.row=row.id;
  return {componentIds:comps,variableIds,styleIds,collectionIds:[p.collection.id,sem.collection.id],componentSetId:set.id};
}

async function wire(){
  let count=0;
  for(const r of routes){if(!refs[r.target])continue;const trigger=r.trigger==='AFTER_TIMEOUT'?{type:r.trigger,timeout:r.timeout}:{type:r.trigger};
    await r.node.setReactionsAsync([{trigger,actions:[{type:'NODE',destinationId:refs[r.target].id,navigation:'NAVIGATE',transition:{type:'DISSOLVE',duration:.24,easing:{type:'EASE_OUT'}}}]}]);count++;
  }return count;
}
