/* The browser holds the participant's records. Each run has its own storage key. */
(() => {
'use strict';
const root = by('practiceRoom');
const panel = by('initiation');
const prefix = 'house-of-life.session.v1.';
const activeKey = 'house-of-life.current-session.v1';
const shapes = ['Circle','Triangle','Square','Wave'];
const channels = {verbal:'Words or sound', visual:'Visual image', body:'Bodily sensation', mixed:'Mixed or other', none:'No content'};
const mounts = {mid:'M1 · center of wall',side:'M2 · side of wall'};
const glyphs = {eye:'E · eye',ear:'H · ear'};
function installation(code) {
    const [glyph, mount] = code.split('-');
    return glyphs[glyph]+' at '+mounts[mount];
}
let preparing=false;
let rooms, trails, workings, practices, run = null, kind = 'home', saveIssue = '', thread = 0;
const el = (tag,text='',cls='') => element(tag,text,cls);
function act(label,fn,primary=false) {
    const b=el('button',label,primary?'primary':''); b.type='button'; b.onclick=fn; return b;
}
function stored(key) {try{return localStorage.getItem(key)}catch{return null}}
function entries() {
    try{return Object.keys(localStorage).filter(k=>k.startsWith(prefix)).map(k=>JSON.parse(stored(k))).filter(x=>x&&x.id&&x.plan).sort((a,b)=>b.started.localeCompare(a.started))}
    catch{return []}
}
function save() {
    if(!run)return;
    try{localStorage.setItem(prefix+run.id,JSON.stringify(run));localStorage.setItem(activeKey,run.id);saveIssue=''}
    catch{saveIssue='This browser could not save your journal. Export it before closing this tab.'}
    const n=by('journalStatus');if(n)n.textContent=saveIssue;
}
function screen() {
    for(const k of ['dialogue','library','path'])by(k).hidden=true;
    for(const k of ['consult','pathTab','browse'])by(k).setAttribute('aria-pressed','false');
    panel.hidden=false;by('keeperTab').setAttribute('aria-pressed','true');
}
function append(parent,...children){parent.append(...children);return parent}
function group(...items){return append(el('div','','toolbar'),...items)}
function section(title,body) {const s=el('section');return append(s,el('h3',title),el('p',body))}
function details(title,...nodes){return append(el('details'),el('summary',title),...nodes)}
function input(parent,label,value,change,opt={}) {
    const box=el('label',label),f=el(opt.multi?'textarea':'input');f.value=value??'';f.maxLength=opt.limit||1200;
    if(opt.type){f.type=opt.type;if(opt.min!=null)f.min=opt.min;if(opt.max!=null)f.max=opt.max;f.step=opt.step||'1'}
    if(opt.hint)f.placeholder=opt.hint;
    f.oninput=()=>{change(f.value);save()};box.append(f);parent.append(box);return f;
}
function select(parent,label,value,items,change){
    const box=el('label',label),f=el('select');
    for(const [val,name] of items){const o=el('option',name);o.value=val;f.append(o)}
    f.value=value;f.onchange=()=>{change(f.value);save()};box.append(f);parent.append(box);return f;
}
function err(msg){const node=by('sessionError');if(node){node.textContent=msg;node.scrollIntoView({block:'nearest'})}}
function go(view){kind=view;render();root.scrollIntoView({block:'start'})}
function newRun(key,id,previous=null) {
    const room=rooms[key],p=room||practices[id];if(!p)return;
    const old=entries().find(x=>x.room===key&&x.lesson===id&&x.plan.mode!=='working'&&!x.finished&&!x.closed);
    if(old&&!previous){run=old;go(old.stage);return}
    run={id:crypto.randomUUID(),room:key,lesson:id,stage:'setup',started:new Date().toISOString(),prior:previous?.id||'',index:0,station:0,records:[],chat:[],
        plan:previous?Object.assign({},previous.plan):{mode:room?.routing?'routing':'experience',intention:'',prediction:p.prediction||p.hypothesis,metric:p.metric||p.measure,direction:'higher',width:'',length:'',position:'',light:room?.light||'Steady diffuse light',voice:'Silent question',state:'Ordinary alertness',duration:'60',revised:'',variantA:room?'':p.a,variantB:room?'':p.b},
        draft:{report:'',score:'',state:'',choice:''}};
    save();go('setup')
}
function resume(s){run=s;go(run.stage)}
function setStage(s){run.stage=s;save();go(s)}
function roomOf(){return rooms[run.room]}
function material(){return roomOf()||practices[run.lesson]}
function runName(s){if(s.plan.mode==='working')return workingTitle(s);return rooms[s.room]?.name||practices[s.lesson]?.title||'Practice'}
function citationList(refs){
    const list=el('ul');for(const [name,url] of refs){const li=el('li');li.append(link(name,url));list.append(li)}return list;
}
function printLink(r){return link('Print the installation plates (PDF)','/library/room-kits/'+r.pack)}
function photo(st){
    const fig=el('figure');
    if(st.control){fig.append(el('div','','field'));fig.lastChild.setAttribute('aria-label','Plain control field')}
    else{const a=link('','/library/images/'+st.image);const im=document.createElement('img');im.src=a.href;im.alt=st.name;im.loading='lazy';
         if(st.rotation){const d=el('div','','rotated');d.append(im);a.append(d)}else a.append(im);fig.append(a)}
    fig.append(el('figcaption',st.caption||'Plain control field.'));return fig;
}
const plans={dendera:[['P · zodiac',50,8]],mendes:[['A · SW',24,82]],address:[['M1',50,8],['M2',80,8]],kom:[['A',10,75],['B / C',50,8]],qv:[['A',50,91],['B',8,86],['C',8,31]],solar:[['A / B',50,8]]};
function diagram(r){
    const f=el('figure'),board=el('div','','floorplan'),w=Number(run.plan.width),len=Number(run.plan.length);
    board.setAttribute('role','img');board.setAttribute('aria-label',r.layout);
    board.style.aspectRatio=w>0&&len>0?String(Math.max(.65,Math.min(2,w/len))):'1.5';
    for(const [txt,x,y] of [...plans[run.room],['Viewing mark',run.room==='mendes'?24:r.routing?65:50,run.room==='mendes'?40:58]]){
        const p=el('span',txt,txt==='Viewing mark'?'viewpoint':'mount');p.style.left=x+'%';p.style.top=y+'%';board.append(p)}
    f.append(board,el('figcaption','Relative floor plan. '+(w>0&&len>0?'Your room: '+w+' × '+len+' m. ':'')+'Labels match the printed plates.'));return f;
}
// Each working keeps its own account. A cycle carries the participant’s chosen words forward.
const workingSteps = ['Prepare the space','Gather your attention','Give the address','Turn inward','Receive','Discern','Close the working'];
const forms = {distinct:'Something distinct came',quiet:'It stayed quiet',tangled:'My attention scattered'};
function workingOf(){return workings[run.room]}
function workingNumber(key){return Object.keys(workings).indexOf(key)+1}
function workingTitle(s){return 'Working '+workingNumber(s.room)+' · '+workings[s.room].title}
function latestWorking(){return entries().find(s=>s.plan.mode==='working')}
function newWorking(key,previous=null){
    const room=rooms[key];
    const id=crypto.randomUUID();
    run={id,room:key,lesson:room.lesson,stage:'working',station:0,started:new Date().toISOString(),
        cycle:previous?.cycle||id,prior:previous?.id||'',carryIn:previous?.conclusion||'',priorAct:previous?.deed||'',
        plan:{mode:'working',intention:'',prediction:'',metric:''},records:[],chat:[],draft:{report:'',form:'',discernment:''}};
    save();go('working');
}
function takeNext(s){
    const next=Object.keys(workings)[workingNumber(s.room)];
    if(!next)return;
    const existing=entries().find(x=>x.prior===s.id&&x.plan.mode==='working');
    if(existing)resume(existing);else newWorking(next,s);
}
function enterCycle(){
    const last=latestWorking();
    if(last)resume(last);else newWorking(Object.keys(workings)[0]);
}
function workingCue(){
    const w=workingOf();
    return [w.prepare,w.opening,w.utterance,w.inward,'Tell me the first thing you remember as you turned back. A few words are enough.',w[run.draft.form==='distinct'?'discern':run.draft.form]||w.discern,w.integration][run.station];
}
function advanceWorking(){
    run.station++;
    save();go('working');
}
function closeWorking(){
    run.records.push({condition:'working',report:run.draft.report,state:forms[run.draft.form],discernment:run.draft.discernment,at:new Date().toISOString()});
    run.finished=new Date().toISOString();setStage('workingClose');
}
function cueAudio(s,cue){
    const speech=window.speechSynthesis;
    if(!speech||!window.SpeechSynthesisUtterance)return;
    const voice=speech.getVoices().find(v=>v.localService&&/^en\b/i.test(v.lang));
    if(!voice)return;
    const b=act('Hear this instruction',()=>{
        speech.cancel();const line=new SpeechSynthesisUtterance(cue);line.voice=voice;line.rate=.88;speech.speak(line);
    });
    s.append(b);
}
function workingView(){
    const s=el('section'),w=workingOf(),r=roomOf(),i=run.station,cue=workingCue();
    s.append(el('p','Working '+workingNumber(run.room)+' of '+Object.keys(workings).length+' · '+r.name,'stamp'),
        el('h3',workingSteps[i]),el('p',cue,'guideWords'));
    cueAudio(s,cue);
    if(i===0){
        s.append(printLink(r),details('See the installation and plates',el('p',r.layout),diagram(r),
            ...r.stations.filter(st=>!st.control).map(photo)),details('Where this working comes from',el('p',w.lineage),citationList(r.readings)));
        if(run.carryIn){
            s.append(el('h3','From the last working'),el('blockquote',run.carryIn),el('p',run.priorAct));
            input(s,'What happened when I took that into my day? (optional)',run.returnNote,v=>run.returnNote=v,{multi:true});
        }
        s.append(el('p',w.invitation));
        input(s,'What I bring to this working',run.plan.intention,v=>run.plan.intention=v,{multi:true});
        s.append(act('I am ready at the wall',()=>{
            if(!run.plan.intention.trim())return err('Give me a few words for what you bring into this room.');
            advanceWorking();
        },true));
    }else if(i<=3){
        if(i===2)s.append(el('blockquote',run.plan.intention));
        const plate=r.passage[Math.min(i-1,r.passage.length-1)].plate;
        s.append(details('See the plate',photo(r.stations.find(st=>st.key===plate))),
            act(['','I have gathered my attention','I have given the address','I have returned'][i],advanceWorking,true));
    }else if(i===4){
        input(s,'My first impression',run.draft.report,v=>run.draft.report=v,{multi:true});
        s.append(el('p','When you are ready, tell me how it was for you.'));
        for(const [k,label] of Object.entries(forms))s.append(act(label,()=>{
            if(!run.draft.report.trim()&&k!=='quiet')return err('Give me the first thing you recall, even if it was a distraction.');
            if(!run.draft.report.trim())run.draft.report='Silence';
            run.draft.form=k;advanceWorking();
        }));
    }else if(i===5){
        s.append(el('blockquote',run.draft.report));
        input(s,'What I notice on a second look (optional)',run.draft.discernment,v=>run.draft.discernment=v,{multi:true});
        const revisit=details('Stay with this threshold once more',el('p','Return to the same position and repeat the inward act once. Keep the first account intact.'));
        revisit.append(el('p',w.inward));
        input(revisit,'What changed or stayed the same on returning? (optional)',run.revisit,v=>run.revisit=v,{multi:true});
        s.append(revisit,act('Bring me back to the room',advanceWorking,true));
    }else{
        s.append(el('p','Face the ordinary room. Name one thing you can see here. You may leave any question unanswered.'));
        input(s,'My act or occasion to revisit this',run.deed,v=>run.deed=v,{multi:true});
        input(s,'Words I choose to carry forward',run.conclusion,v=>run.conclusion=v);
        s.append(act('Close this working',()=>{
            if(!run.deed?.trim()||!run.conclusion?.trim())return err('Choose a reminder and a time or act. “Leave this open” is a valid choice.');
            closeWorking();
        },true));
    }
    return s;
}
function workingClose(){
    const s=el('section'),n=workingNumber(run.room),total=Object.keys(workings).length;
    s.append(el('h3','What you carried out'),el('blockquote',run.conclusion),el('p',run.deed),
        details('Read my account',el('p',run.plan.intention),el('p',run.draft.report),el('p',run.draft.discernment),el('p',run.revisit||'')));
    if(n<total)s.append(el('p','Return when you have had the chance to take this working into your day.'),
        act('Continue to working '+(n+1)+' · '+Object.values(workings)[n].title,()=>takeNext(run),true));
    else{
        s.append(el('h3','The six workings in your words'));
        const cycle=entries().filter(x=>x.cycle===run.cycle&&x.finished).sort((a,b)=>workingNumber(a.room)-workingNumber(b.room));
        for(const item of cycle)s.append(section(workings[item.room].title,item.conclusion+' — '+item.deed));
        s.append(el('p','After the occasion you chose, come back to your first petition. What can you hear in it now that you missed at the beginning?'));
        input(s,'After taking the last working into my day',run.followThrough,v=>run.followThrough=v,{multi:true});
        s.append(act('Export my six workings',()=>download(entries().filter(x=>x.cycle===run.cycle))),act('Begin a fresh cycle',()=>newWorking(Object.keys(workings)[0])));
    }
    s.append(act('Export this working',()=>download([run])));return s;
}

function overview(){
    screen();root.replaceChildren();const last=entries().find(s=>!s.finished&&!s.closed);
    const cycle=latestWorking();
    root.append(el('h2','The six workings'),el('p',cycle?'Your words from each working travel with you. Return to the point where you paused.':'Begin at Kom Ombo with a petition you have never quite managed to say. I will meet you at the wall, give you the words for the first address, and wait while you listen.'),
        group(act(cycle?'Return to my initiation':'Begin my initiation',enterCycle,true)),
        details('The route through the six workings',...Object.values(workings).map((w,i)=>section((i+1)+' · '+w.title,w.capacity))));
    if(last&&last.plan.mode!=='working')root.append(group(act('Resume · '+runName(last),()=>resume(last),true)));
    root.append(el('h2','Choose a chamber'));
    const cards=el('div','','roomCards');
    for(const [key,r] of Object.entries(rooms)){
        const a=el('article','','roomCard');
        const im=document.createElement('img');im.src='/library/images/'+(key==='kom'?r.stations[1].image:r.stations[0].image);
        im.alt=r.stations[key==='kom'?1:0].name;a.append(im,el('h3',r.name),el('p',r.aim),act('Set up this room',()=>newRun(key,r.lesson),key==='address'));cards.append(a)}
    root.append(cards,details('How I am using BassForge’s receiver hypothesis',
        el('p','I treat a glyph group as a proposed address, its physical placement as the routing condition, and your state of attention as the receiver condition. The output to record is specific content: a phrase, image, direction, sequence, silence, or a correctly identified concealed target. Record both a change in experience and, when testing a hidden target, whether the information was accurate.'),
        ...trails.map(([name,url,why])=>append(el('p'),link(name,url),document.createTextNode(' '+why)))));
    const ask=el('form','','panel');ask.append(el('label','Tell me what you want to do'));const field=el('textarea');field.setAttribute('aria-label','Tell the Keeper what you want to do');field.placeholder='Take me through the gate, help me set up the listening chamber, or test whether a glyph gives access to hidden information.';ask.append(field);
    const send=el('button','Speak to the Keeper','primary');send.type='submit';ask.append(send);
    ask.onsubmit=e=>{e.preventDefault();const v=field.value.trim();if(!v)return;
        if(window.routeInitiation(v))return;
        if(/resume|continue where/i.test(v)&&last){resume(last);return}
        const key=/dendera|dendara|zodiac|light.selected sign|third eye drops/i.test(v)?'dendera':/mendes|shu|naos|shrine|bassforge.*receiver/i.test(v)?'mendes':/solar|nedjmet|optic|light path/i.test(v)?'solar':/address|database|chip|glyph|switch|center|centre/i.test(v)&&!/hidden|conceal|target/i.test(v)?'address':/gate|portal|hidden|conceal|target|waypoint|nefertari/i.test(v)?'qv':/listen|kom|temple|room|chamber|ritual|initiat|phase (?:one|1)|begin/i.test(v)?'kom':null;
        if(key){const tracking=entries().some(x=>x.room===key&&x.plan.mode!=='working'&&!x.finished&&!x.closed);newRun(key,rooms[key].lesson);
            if(!tracking){run.plan.intention=v;if(!rooms[key].routing&&/hidden|conceal|unseen target|external information/i.test(v))run.plan.mode='target';save();render()}return}
        if(routeCommand(v))return;
        tab(true);by('mode').value='Esoteric guide';by('question').value=v;by('ask').requestSubmit()};
    root.append(group(act('My practice journal',()=>go('journal'))),ask);
}
function currentSource(){
    const r=roomOf();if(r)return details('Inspect the sources and the proposed mechanism',el('p',r.basis),el('p',r.mechanism),el('p',r.address),el('p',r.alternative),citationList(r.readings));
    const p=material();return details('Inspect the sources',el('p',p.lineage),citationList(p.sources));
}
function setup() {
    const r=roomOf(),p=material(),body=el('section');
    if(r){
        const images=el('div','','wallPlates');
        for(const st of r.stations.filter(item=>!item.control)){
            const figure=photo(st),caption=figure.querySelector('figcaption');
            caption.prepend(el('strong',st.key+' · '+st.name+' '));
            images.append(figure);
        }
        body.append(el('p',r.aim,'guideWords'),printLink(r),images,el('h3','Place the stations'),el('p',r.layout),diagram(r),el('p',r.materials));
        for(const st of r.stations)body.append(details(st.key+' · '+st.name,el('p',st.mount)));
        body.append(details('Set the room dimensions and viewing position',
            el('p','Enter your usable wall-to-wall dimensions if you want the diagram to reflect the shape of your room. Keep the chair and plates at the same marks across passes.')));
        const d=body.lastChild;
        for(const [k,name] of [['width','Width (metres)'],['length','Length (metres)']]){
            const field=input(d,name,run.plan[k],v=>run.plan[k]=v,{type:'number',min:.1,max:100,step:'.1'});
            field.onchange=()=>{const f=body.querySelector('.floorplan')?.closest('figure');if(f)f.replaceWith(diagram(r))}}
        input(d,'Viewing mark, distance and image size',run.plan.position,v=>run.plan.position=v,{hint:'For example, seated 1.2 m from a 25 cm print'});
    }else body.append(el('p',p.opening,'guideWords'));
    if(r){
        body.append(section('What this arrangement could give access to',r.address),currentSource(),
            group(act('Enter the six workings',enterCycle),act('Lead me through the intact arrangement',()=>{run.plan.mode='passage';setStage('riteEntry')},true),
                  act('Test the arrangement with a comparison',()=>setStage('before'))));
    }else body.append(currentSource(),act('Enter the practice',()=>setStage('before'),true));
    return body;
}
function riteEntry(){
    const s=el('section');
    s.append(el('p','Bring me one question. We will follow the intact image or route. I’ll wait at each station until you return.','guideWords'));
    input(s,'The question I am taking inside',run.plan.intention,v=>run.plan.intention=v,{multi:true});
    select(s,'How I am entering the room',run.plan.state,[['Ordinary alertness','Ordinary alertness'],['Quiet absorption','Quiet absorption'],['Naturally dreamlike, seated','Naturally dreamlike, seated']],v=>run.plan.state=v);
    s.append(el('p','Keep the print visible. Sit if you prefer. For quiet absorption, allow your ordinary breathing to settle while your attention gathers on the whole surface.'),
        act('Take me to the first station',()=>{
            if(!run.plan.intention.trim())return err('Give me the question you want to carry.');
            run.locked=new Date().toISOString();setStage('ritePass');
        },true));
    return s;
}
function ritePass(){
    const r=roomOf(),i=run.station,step=r.passage[i],s=el('section');
    const st=r.stations.find(item=>item.key===step.plate);
    s.append(el('p','Station '+(i+1)+' of '+r.passage.length+' · Plate '+step.plate,'stamp'),el('h3',step.name),el('p',step.cue,'guideWords'),
        details('View this station',photo(st)),details('The question I brought',el('p',run.plan.intention)));
    const last=i===r.passage.length-1;
    s.append(act(last?'I have returned from the room':'Lead me to the next station',()=>{
        if(last){setStage('riteRecord');return}
        run.station++;save();render();
    },true));return s;
}
function riteRecord(){
    const s=el('section');
    s.append(el('p','Now that you have turned away, tell me what came through first. Preserve a phrase in its original wording or give the first recognizable detail of an image. Silence belongs here too.','guideWords'));
    input(s,'What came first',run.draft.report,v=>run.draft.report=v,{multi:true});
    input(s,'My state at that moment',run.draft.state,v=>run.draft.state=v);
    s.append(act('Seal my account and close the passage',()=>{
        if(!run.draft.report.trim()||!run.draft.state.trim())return err('Enter your observation and your state to close this passage.');
        run.records.push({condition:'intact',report:run.draft.report,state:run.draft.state,at:new Date().toISOString()});
        run.finished=new Date().toISOString();setStage('riteClose');
    },true));return s;
}
function riteClose(){
    const s=el('section'),r=roomOf(),rec=run.records[0];
    s.append(el('h3','What you brought back'),el('p',run.plan.intention),el('blockquote',rec.report),el('p',rec.state),
        section('The proposed operation',r.mechanism),el('p',r.alternative),currentSource(),
        act('Test this arrangement with a comparison',()=>{
            const original=run;newRun(original.room,original.lesson);
            if(!run.locked&&run.stage==='setup'){
                run.plan.intention=original.plan.intention;run.plan.state=original.plan.state;run.originPassage=original.id;save();render();
            }
        },true),act('Export this passage',()=>download([run])));
    return s;
}
function prepare(){
    const p=material(),form=el('section');const plan=run.plan;
    form.append(el('p','Before you enter, give me the question you will carry. I’ll hold it fixed as the installation changes.','guideWords'));
    input(form,'My question or intention',plan.intention,v=>plan.intention=v,{multi:true,hint:'What do I want this particular arrangement to let me receive or recognize?'});
    if(roomOf()&&!roomOf().routing){
        select(form,'What shall we test?',plan.mode,[['experience','A change in the content or quality of my experience'],['target','Access to independently concealed information']],v=>{plan.mode=v;run.stage='before';save();render()});
    }
    if(plan.mode==='routing'){
        form.append(el('p','I will call eight installations in shuffled order. You will encounter each glyph at each mount twice. After each pass I will seal your first impression before showing you the categories. If someone is with you, ask them to change the cards and keep the unused mount covered.'));
        input(form,'My working hypothesis',plan.prediction,v=>plan.prediction=v,{multi:true});
        form.append(el('p','My scoring rule counts an image after the eye or words or sound after the ear as a predicted pairing. Mixed, bodily and empty reports remain in the denominator. You can record a different prediction above and inspect every trial at the end.'));
    }else if(plan.mode==='target'){
        form.append(el('p','We’ll use eight attempts in a shuffled order, four with each room arrangement. The browser selects and seals one of four equally likely shapes before each guess. Keep feedback hidden until the block ends. An unguessed trial stays unscored.'));
        input(form,'My prediction for this block',plan.targetPrediction||'I will identify more targets in the intended arrangement than in the comparison.',v=>plan.targetPrediction=v,{multi:true});
    }else{
        input(form,'My working hypothesis',plan.prediction,v=>plan.prediction=v,{multi:true});
        input(form,'What I will score from 0 to 10',plan.metric,v=>plan.metric=v,{multi:true});
        select(form,'Before seeing the result, I predict the intended arrangement will score',plan.direction,[['higher','Higher'],['lower','Lower'],['same','The same']],v=>plan.direction=v);
    }
    if(!roomOf()){
        input(form,'Intended pass',plan.variantA,v=>plan.variantA=v,{multi:true});
        input(form,'Comparison pass',plan.variantB,v=>plan.variantB=v,{multi:true});
    }
    select(form,'Starting state I intend to use on both passes',plan.state,[['Ordinary alertness','Ordinary alertness'],['Quiet absorption','Quiet absorption'],['Naturally dreamlike, seated','Naturally dreamlike, seated']],v=>plan.state=v);
    input(form,'Light and sound to hold fixed',plan.light,v=>plan.light=v);
    input(form,'How I will address the room',plan.voice,v=>plan.voice=v);
    input(form,'Seconds at the final station in each pass',plan.duration,v=>plan.duration=v,{type:'number',min:5,max:300});
    if(run.prior)input(form,'What I am changing on this repeat',plan.revised,v=>plan.revised=v,{hint:'Leave empty for the same protocol'});
    form.append(el('p','For quiet absorption, sit with eyes open, soften your gaze, and let ordinary breathing settle. If a dreamlike state is already present, use head turns from the chair. Record the state you actually experience each time.'),
        act('Fix my prediction and enter',async()=>{
            if(!plan.intention.trim()||!(plan.mode==='target'?(plan.targetPrediction||'default').trim():plan.prediction.trim()&&plan.metric.trim())||!Number.isFinite(+plan.duration)||+plan.duration<5||+plan.duration>300)return err('Give me a question, a prediction and a duration between 5 and 300 seconds.');
            if(run.locked||preparing)return;preparing=true;
            try{if(plan.mode==='target'&&!plan.targetPrediction)plan.targetPrediction='I will identify more targets in the intended arrangement than in the comparison.';
                await lockPlan();setStage('arrival')}catch{err('The browser could not prepare the session. Please try again.')}finally{preparing=false}
        },true));
    return form;
}
function random(n){const buf=new Uint32Array(1);const max=0x100000000-0x100000000%n;do{crypto.getRandomValues(buf)}while(buf[0]>=max);return buf[0]%n}
function shuffle(list){for(let j=list.length-1;j>0;j--){const k=random(j+1);[list[j],list[k]]=[list[k],list[j]]}return list}
async function seal(s){const bytes=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(s));return Array.from(new Uint8Array(bytes),b=>b.toString(16).padStart(2,'0')).join('')}
async function lockPlan(){
    let seq=run.plan.mode==='target'?shuffle(['A','A','A','A','B','B','B','B']):shuffle(['A','B']);
    if(run.plan.mode==='routing'){
        const block=['eye-mid','eye-side','ear-mid','ear-side'];
        seq=shuffle([...block,...block]);
    }
    const prior=run.prior&&entries().find(s=>s.id===run.prior);
    if(prior?.order?.length===2&&seq.length===2)seq=[...prior.order].reverse();
    run.order=seq;
    if(run.plan.mode==='target'){
        const salt=crypto.randomUUID();const targets=seq.map(()=>random(4));const commitment=await seal([run.id,salt,...targets].join('|'));
        run.blind={salt,targets,commitment};
    }
    run.locked=new Date().toISOString();
}
function arrival(){
    const s=el('section');s.append(el('p','Settle at your starting mark. Keep enough light to see each plate and move comfortably. For this run, your question is:','guideWords'),el('blockquote',run.plan.intention),
        el('p','You chose '+run.plan.state.toLowerCase()+'. Let the room become quiet for a moment. You can pause at any stage. I’ll give you one station at a time.'));
    if(run.blind)s.append(details('Sealed target block',el('p','SHA-256 commitment made before your first guess.'),el('pre',run.blind.commitment)));
    s.append(act('I’m ready for the first station',()=>setStage('pass'),true));return s;
}
function sequence(){
    const r=roomOf(),a=run.order[run.index]==='A';
    if(r?.routing){
        const glyph=run.order[run.index].split('-')[0];
        const card=r.stations.find(st=>st.key===(glyph==='eye'?'E':'H'));
        return [{...card,act:'Sit on the viewing mark. Face the mounted card and let your gaze settle. Bring your fixed question to mind once. Stay with the surface for the agreed time. When you turn away, keep the first impression in its original form.'}];
    }
    if(!r)return [{key:'',name:'Your practice',act:a?run.plan.variantA:run.plan.variantB}];
    if(run.room==='kom')return [r.stations[0],r.stations[a?1:2]];
    if(r.conditions||run.room==='mendes')return [r.stations[0]];
    if(run.room==='solar')return [r.stations[a?0:1]];
    const walk=(st,i)=>Object.assign({},st,{act:i===0?st.act:(i===1?'At the corner, face the plate mounted here. Pause as if permission to continue depended on recognizing who is there.':'Turn along the adjoining wall and meet the last plate. Let a next action, image or silence register. Then return to the starting mark.')});
    return (a?r.stations:[r.stations[0],r.stations[2],r.stations[1]]).map(walk);
}
function instruction(){
    if(run.stage==='working')return workingCue();
    if(run.stage==='workingClose')return 'Return to the act you chose and recall what happened in your day.';
    if(run.stage==='ritePass')return roomOf().passage[run.station].cue;
    if(run.stage==='riteEntry')return 'Bring one question to the intact installation.';
    if(run.stage==='riteRecord')return 'Record what came first and the state in which you perceived it.';
    if(run.stage==='riteClose')return 'Use the intact account to select a comparison for a new run.';
    if(run.stage==='pass'){
        const assignment=roomOf()?.conditions?.[run.order[run.index]];
        return [assignment,sequence()[run.station].act].filter(Boolean).join(' ');
    }
    if(run.stage==='guess')return 'Record the first content you experienced and your actual state before seeing any interpretation. Then commit your score or guess.';
    if(run.stage==='review')return 'Compare your fixed prediction with both conditions. Decide what to retain or revise on a fresh run.';
    if(run.stage==='setup')return roomOf()?.layout||material().opening;
    return 'Set your fixed question, prediction and comparison before entering the room.';
}
function pass(){
    const steps=sequence(),st=steps[run.station],r=roomOf();
    const body=el('section');body.append(el('p','Pass '+(run.index+1)+' of '+run.order.length+' · Station '+(run.station+1)+' of '+steps.length,'stamp'));
    if(!run.station&&r){
        const swap=run.order[run.index]==='B';
        const cue=r.conditions?r.conditions[run.order[run.index]]:run.room==='mendes'?(swap?'Remove the top and side wings. Keep the print and seat where they were.':'Put the matte side wings and top in place around the print. Keep the front open.'):
            r.routing?'Mount '+installation(run.order[run.index])+'. Cover the other mount, fold the caption behind the card and set the unassigned print face-down.':run.room==='kom'?(swap?'Cover the far niche with plate C.':'Uncover plate B at the far wall.'):
            run.room==='qv'?(swap?'Put plate C at the corner and B farther along the wall.':'Put plate B at the corner and C farther along the wall.'):
            'Mount only plate '+(swap?'B':'A')+' at the viewing mark.';
        body.append(el('p',cue))}
    body.append(el('h3',(st.key?st.key+' · ':'')+st.name),el('p',st.act,'guideWords'));
    if(st.image||st.control)body.append(details('Show the plate on this screen',photo(st)));
    if(run.station===steps.length-1){
        body.append(el('p','Remain at this station for your chosen '+run.plan.duration+' seconds. Return to the guide when you are ready.'),
            act('I’m back. Record what arrived.',()=>setStage('guess'),true));
    }else body.append(act('Take me to the next station',()=>{run.station++;save();render()},true));
    return body;
}
function response(){
    const s=el('section'),d=run.draft,hidden=run.plan.mode==='target';
    s.append(el('p','What arrived first? Give me the actual words, image, sequence or sensation before trying to explain it. “Nothing” is a complete observation.','guideWords'));
    input(s,'First content received',d.report,v=>d.report=v,{multi:true});
    input(s,'My actual state during this pass',d.state,v=>d.state=v,{hint:'For example, absorbed, ordinary, distracted, dreamlike'});
    const routing=run.plan.mode==='routing';
    if(routing&&!d.rawLocked){
        s.append(act('Seal the first impression',()=>{
            if(!d.report.trim()||!d.state.trim())return err('Record your first impression and your state. “Nothing” is a complete entry.');
            d.rawLocked=true;save();render();
        },true));return s;
    }
    if(routing){
        s.querySelectorAll('input,textarea').forEach(f=>f.readOnly=true);
        select(s,'Classify the first impression',d.choice,[['','Choose a category'],...Object.entries(channels)],v=>d.choice=v);
    }else if(hidden){
        select(s,'My one target choice',d.choice,[['','Choose one shape'],...shapes.map((name,i)=>[String(i),name])],v=>d.choice=v);
    }else input(s,run.plan.metric,d.score,v=>d.score=v,{type:'number',min:0,max:10});
    s.append(act(routing?'Commit this classification':hidden?'Lock my observation and guess':'Lock my observation and score',()=>{
        if(!d.report.trim()||!d.state.trim())return err('Give me the first content and your state. “Nothing” and “ordinary” are valid entries.');
        if(routing && !Object.hasOwn(channels,d.choice))return err('Classify the first content before continuing.');
        if(hidden && !/^[0-3]$/.test(d.choice))return err('Choose one of the four shapes.');
        if(!routing&&!hidden&&!/^(?:10|[0-9])$/.test(d.score))return err('Enter a whole-number score between 0 and 10.');
        const value=routing?d.choice:Number(hidden?d.choice:d.score);
        run.records.push({condition:run.order[run.index],report:d.report,state:d.state,value,at:new Date().toISOString()});
        run.index++;run.station=0;run.draft={report:'',state:'',score:'',choice:''};
        if(run.index===run.order.length){run.finished=new Date().toISOString();setStage('review')}
        else setStage('pass')
    },true));return s;
}
function result(s){
    if(s.plan.mode==='working')return s.conclusion+' — '+s.deed;
    if(s.plan.mode==='passage')return 'Intact passage · '+s.records[0].report;
    if(s.plan.mode==='routing'){
        const hits=(glyph,mount)=>s.records.filter(row=>row.condition===glyph+'-'+mount&&row.value===(glyph==='eye'?'visual':'verbal')).length;
        return ['mid','side'].map(m=>{
            const eye=hits('eye',m),ear=hits('ear',m);
            return mounts[m]+': eye followed by an image '+eye+'/2, ear followed by words or sound '+ear+'/2. Predicted pairings '+(eye+ear)+'/4.';
        }).join(' ');
    }
    if(s.plan.mode==='target'){
        const correct=side=>s.records.reduce((n,r,i)=>n+Number(r.condition===side&&s.blind.targets[i]===r.value),0);
        return 'Intended room: '+correct('A')+'/4 correct. Comparison room: '+correct('B')+'/4 correct. Chance expectation is 1/4 in each condition (2 correct across eight). A single small block can vary widely.';
    }
    const a=s.records.find(x=>x.condition==='A')?.value,b=s.records.find(x=>x.condition==='B')?.value;
    const sign=a>b?'higher':a<b?'lower':'same';
    return 'Intended arrangement '+a+'/10. Comparison '+b+'/10. You predicted '+s.plan.direction+'; the intended arrangement scored '+(sign==='same'?'the same':sign)+' in this run. '+(sign===s.plan.direction?'This run matched the direction you chose.':'Keep this result alongside the prediction; it gives you a reason to revisit it.');
}
function review(){
    const s=el('section'),r=roomOf(),p=material();
    s.append(el('p','You asked: '+run.plan.intention,'guideWords'),el('p','Your fixed prediction: '+(run.plan.mode==='target'?run.plan.targetPrediction:run.plan.prediction)),el('h3','What happened'),el('p',result(run)));
    for(const [i,rec] of run.records.entries()){
        const label=r?.routing?installation(rec.condition):rec.condition==='A'?'Intended':'Comparison';
        s.append(append(el('div','','journalEntry'),el('strong', 'Pass '+(i+1)+' · '+label),el('p',rec.report),el('small',rec.state+' · '+(r?.routing?channels[rec.value]:run.blind?'Chose '+shapes[rec.value]+', target '+shapes[run.blind.targets[i]]:rec.value+'/10'))))}
    if(run.blind){
        const blind=run.blind,id=run.id,n=el('p','Verifying the target block…');s.append(details('Verify the preselected targets',n,el('pre',blind.commitment)));
        seal([id,blind.salt,...blind.targets].join('|')).then(v=>n.textContent=v===blind.commitment?'The revealed sequence matches the commitment made before your first guess.':'The saved target sequence does not match its original commitment.');}
    if(r?.routing)s.append(section('Test your reading of the reports','Give someone the eight raw reports in shuffled order, with the glyphs and mounts hidden. Have them classify the first distinct content using the same five categories. On a fresh block, compare against a visually matched unfamiliar motif. Eight trials are a pilot; keep empty and contradictory records.'));
    const context=r?r.mechanism:p.lineage;
    s.append(section('How I would read this',context),el('p',r?r.alternative:p.rival),el('p',r?r.compare:'On your next run, keep the measure fixed and reverse the order.'));
    const prior=entries().find(x=>x.id===run.prior&&x.finished);
    if(prior)s.append(section('Your preceding run',result(prior)+' Compare what you held fixed. '+(run.plan.revised?'Your declared change was '+run.plan.revised+'.':'')));
    input(s,'What I would keep, change or test next',run.conclusion||'',v=>run.conclusion=v,{multi:true});
    s.append(currentSource(),group(act('Repeat this experiment',()=>newRun(run.room,run.lesson,run),true),act('Export this record',()=>download([run])),act('Choose another chamber',()=>go('home'))));
    return s;
}
function download(rows){
    const blob=new Blob([JSON.stringify({edition:1,sessions:rows.map(s=>{if(!s.blind||s.finished)return s;return {...s,blind:{commitment:s.blind.commitment}}})},null,2)],{type:'application/json'});
    const url=URL.createObjectURL(blob),a=el('a');a.href=url;a.download='House-of-Life-practice-journal.json';document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000)
}
function journal(){
    const list=entries();root.append(el('h2','My practice journal'));
    if(!list.length)root.append(el('p','Your first session will appear here when you choose a chamber.'));
    for(const s of list){
        const row=el('article','','journalEntry');row.append(el('h3',runName(s)),el('p',s.plan.intention||'Room setup'),el('small',new Date(s.started).toLocaleString()+' · '+(s.finished?'Complete':s.closed?'Stopped':'In progress')));
        if(s.finished)row.append(el('p',result(s)));
        row.append(group(act(s.finished?'Read my results':'Return to this session',()=>resume(s))));root.append(row)}
    root.append(group(act('Choose a chamber',()=>go('home')),act('Export journal',()=>download(list))));return;
}
function askKeeper(){
    const active=run;const s=el('details');s.append(el('summary','Speak to the Keeper during this step'));
    const msg=el('div');for(const turn of active.chat||[])msg.append(el('p','You: '+turn.q),el('p','Keeper: '+turn.a));s.append(msg);
    const f=el('form'),field=input(f,'My question','',()=>{},{multi:true,limit:1800});const submit=el('button','Ask the Keeper');submit.type='submit';f.append(submit);s.append(f);
    f.onsubmit=async e=>{
        e.preventDefault();const q=field.value.trim();if(!q||submit.disabled)return;submit.disabled=true;
        const status=el('p','Considering your question…');msg.append(status);
        const context={stage:active.stage,instruction:instruction(),room:active.room||'',intention:active.plan.intention,prediction:active.plan.mode==='target'?active.plan.targetPrediction||'':active.plan.prediction,metric:active.plan.metric,observations:active.records.map(x=>x.report).join(' / ').slice(-2000),previous:active.conclusion||''};
        if(active.plan.mode==='working'){
            context.observations=[active.draft.report,active.draft.discernment,active.revisit].filter(Boolean).join(' / ').slice(0,2000);
            context.previous=[active.carryIn,active.returnNote,active.conclusion].filter(Boolean).join(' / ').slice(0,2000);
        }
        try{
            const res=await fetch('/ask',{method:'POST',headers:{'Content-Type':'application/json','X-Guide-Token':token},body:JSON.stringify({q,mode:'Esoteric guide',lesson:active.lesson,session:context,history:active.chat.slice(-3)})});
            if(!res.ok)throw Error();const d=await res.json();
            active.chat.push({q,a:d.answer});if(run===active)save();
            status.textContent='You: '+q;msg.append(el('p','Keeper: '+d.answer));if(d.notice)msg.append(el('small',d.notice));
            if(d.sources?.length)msg.append(details('Sources behind this reply',citationList(d.sources.map(x=>[x.title,x.url]))));
            field.value='';
        }catch{status.textContent='I couldn’t reach the local guide. Your question is still here.'}finally{submit.disabled=false}
    };return s;
}
function render(){
    window.speechSynthesis?.cancel();screen();root.replaceChildren();
    panel.querySelector('h1').hidden=kind==='working'||kind==='workingClose';
    panel.querySelector('.sub').hidden=kind==='working'||kind==='workingClose';
    if(kind==='home'){overview();return}
    if(kind==='journal'){journal();return}
    if(!run){overview();return}
    const labels={working:'Initiation with the Keeper',workingClose:'Working closed',riteEntry:'Prepare to enter',ritePass:'Inside the room',riteRecord:'Return to the threshold',riteClose:'Passage completed',setup:'Build the chamber',before:'Fix the experiment',arrival:'Enter the chamber',pass:'At the station',guess:'Receive and record',review:'Read the result'};
    root.append(el('p',labels[kind],'stamp'),el('h2',runName(run)));
    const views={working:workingView,workingClose,setup,riteEntry,ritePass,riteRecord,riteClose,before:prepare,arrival,pass,guess:response,review};
    root.append(views[kind](),askKeeper(),el('p','','feedback'));root.lastChild.id='sessionError';root.lastChild.setAttribute('role','alert');
    const footer=group(act(kind==='working'?'Pause this working':'Pause and return to chambers',()=>{save();go('home')}),act('My practice journal',()=>go('journal')));
    const status=el('small',saveIssue,'feedback');status.id='journalStatus';root.append(footer,status);
}
async function init(){
    const r=await fetch('/chamber-data'),p=await fetch('/practice-data');
    if(!r.ok||!p.ok)throw Error();const data=await r.json();rooms=data.rooms;trails=data.trails;workings=data.workings;practices=await p.json();
    window.routeInitiation=text=>{
        if(/^(?:please )?(?:initiate me|take me|lead me|guide me) (?:into|through) (?:phase|working) (?:one|1)(?: of (?:my|the) initiation)?[.!?]?$/i.test(text.trim())){enterCycle();return true}
        if(!/^(?:initiate me(?:\s+(?:into|in|through)\s+(?:true magick|the six workings|higher awareness))?|(?:please |i want to |i would like to |let.s |take me through |guide me through |walk me through |begin |start |resume |continue |practice |practise |learn |enter |my |the )*(?:initiation|six workings|true magick|ritual magick|initiatory path))(?: please)?[.!?]?$/i.test(text.trim()))return false;
        enterCycle();return true;
    };
    window.startPractice=id=>{const pair=Object.entries(rooms).find(([,r])=>r.lesson===id);newRun(pair?.[0]||'',id)};
    by('keeperTab').onclick=()=>go('home');
    const par=new URLSearchParams(location.search);
    if(par.get('initiation')==='1'){enterCycle();return}
    if(rooms[par.get('room')]){newRun(par.get('room'),rooms[par.get('room')].lesson);return}
    if(practices[par.get('session')]){window.startPractice(par.get('session'));return}
    if(valid(linkedLesson)||location.hash==='#path')return;
    if(comparisonKey||focus||par.has('desk')){tab(true);return}
    go('home');
}
init().catch(()=>{root.replaceChildren(el('p','The room library could not load.'),act('Reopen the guide',()=>location.reload()))});
})();
