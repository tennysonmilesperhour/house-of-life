const phases = JSON.parse(by('roadmap-data').textContent);
const lessons = phases.flatMap(p => p.steps);
const storageKey = 'house-of-life.guided-path.v1';
let activeLesson = null;
let saved = {};
try { saved = JSON.parse(localStorage.getItem(storageKey)) || {}; } catch {}
const valid = id => lessons.some(s => s.id === id);
let current = valid(saved.current) ? saved.current : null;
const completed = new Set((Array.isArray(saved.completed) ? saved.completed : []).filter(valid));
const notes = saved.notes && typeof saved.notes === 'object' ? saved.notes : {};
function savePath() {
    try {
        localStorage.setItem(storageKey, JSON.stringify({current, completed:[...completed], notes}));
    } catch {
        by('saveInfo').textContent = 'Browser storage is unavailable. This tab will keep your place until you close it.';
    }
    by('beginPath').textContent = current ? 'Resume the guided path' : 'Begin the guided path';
}
function button(title, action, cls) {
    const b = element('button', title, cls);
    b.type = 'button'; b.onclick = action; return b;
}
function teach(id, message='') {
    if (!valid(id)) return;
    current = id; savePath();
    by('keeperTab').setAttribute('aria-pressed',false);
    for (const key of ['dialogue','library','initiation']) by(key).hidden = true;
    by('path').hidden = false;
    for (const key of ['consult','browse','pathTab']) by(key).setAttribute('aria-pressed', key === 'pathTab');
    const n = lessons.findIndex(s => s.id === id), step = lessons[n];
    const phase = phases.find(p => p.steps.includes(step));
    const card = by('lesson'); card.replaceChildren();
    card.append(element('small', 'Phase '+id.split('.')[0]+' · '+phase.title+' · about '+step.minutes+' minutes','kicker'),
                element('h2',id+'  '+step.title),element('p',phase.aim));
    if (message) card.append(element('p', message, 'kicker'));
    if(step.opening)card.append(element('p',step.opening));
    card.append(element('p',step.context));
    const firstImage = step.sources.find(s => s[2].endsWith('.jpg'));
    if (firstImage) {
        const f=document.createElement('figure'), a=link('', '/'+firstImage[2]), img=new Image();
        img.alt=firstImage[0]; img.src='/'+firstImage[2]; a.append(img);
        f.append(a,element('figcaption', firstImage[0]+' · '+(step.imageCredit || 'Museo Egizio, Torino'))); card.append(f);
    }
    const sources=document.createElement('ul');
    for (const [label,url,path] of step.sources) {
        const item=document.createElement('li'); item.append(link(label,url));
        if(path)item.append(link('Open local copy','/'+path+(path.endsWith('.pdf') ? (url.match(/#page=\d+$/)||[''])[0] : ''))); sources.append(item);
    }
    for(const [label,witness,sentence] of (step.passages||[])){
        const item=element('li','');
        item.append(link(label,'/corpus?text='+encodeURIComponent(witness)+'#'+encodeURIComponent(sentence)));
        sources.append(item);
    }
    card.append(sources);
    const practice=element('section','','panel');
    practice.append(element('h3','Try it'),element('p',step.practice),element('h3','Before you move on'),element('p',step.check));
    practice.append(button('Have the Keeper guide me through this',()=>window.startPractice(id),'primary'));
    card.append(practice);
    const label=element('label','Your observation (optional)'); label.htmlFor='pathNote';
    const note=document.createElement('textarea');note.id='pathNote';note.value=notes[id]||'';
    note.oninput=()=>{notes[id]=note.value;savePath()};card.append(label,note);
    const actions=element('div','','toolbar');
    function discuss(question=''){
        activeLesson=id;focus=null;tab(true);by('selected').hidden=false;
        by('selected').replaceChildren(element('small','Discussing '+id+' · '+step.title+' '),
            button('Remove',()=>{activeLesson=null;by('selected').hidden=true}),
            button('Back to lesson',()=>teach(id)));
        by('question').value=question;by('question').focus();
        if(question)by('ask').requestSubmit();
    }
    const askForm=element('form','','toolbar'), field=document.createElement('input');
    field.required=true;field.maxLength=1800;field.setAttribute('aria-label','Ask about this lesson or request a phase');
    field.placeholder='Ask about this lesson, or say “next phase”';
    const send=element('button','Ask the guide','primary');send.type='submit';askForm.append(field,send);
    askForm.onsubmit=e=>{e.preventDefault();const q=field.value.trim();if(q&&!busy&&!routeCommand(q))discuss(q)};
    card.append(askForm);
    const finish=button(completed.has(id)?'Completed · mark unfinished':'Mark complete',()=>{
        if(completed.has(id)){completed.delete(id);teach(id);return}
        completed.add(id);
        teach(id,completed.size===lessons.length?'You have completed the path. Your notes are here whenever you revisit a lesson.':'Lesson complete.');
    });
    actions.append(finish);card.append(actions);
    const nav=element('div','','toolbar');
    if(n>0)nav.append(button('Previous lesson',()=>teach(lessons[n-1].id)));
    if(n+1<lessons.length)nav.append(button('Next lesson',()=>teach(lessons[n+1].id),'primary'));
    card.append(nav);
    by('progress').textContent=completed.size+' of '+lessons.length+' lessons completed';
    by('outline').replaceChildren();
    phases.forEach((p,i)=>{
        const group=document.createElement('details');group.open=p===phase;
        group.append(element('summary','Phase '+(i+1)+' · '+p.title));
        for(const s of p.steps){
            const b=button((completed.has(s.id)?'✓ ':'')+s.id+'  '+s.title,()=>teach(s.id));
            if(s.id===current)b.setAttribute('aria-current','step');group.append(b);
        }
        by('outline').append(group);
    });
    window.scrollTo(0,0);
}
const numbers={one:1,two:2,three:3,four:4,five:5,six:6,seven:7,eight:8,nine:9,ten:10,eleven:11,first:1,second:2,third:3,fourth:4,fifth:5,sixth:6,seventh:7,eighth:8,ninth:9,tenth:10,eleventh:11};
function routeCommand(raw) {
    if(window.routeInitiation?.(raw))return true;
    let q=raw.toLowerCase().trim().replace(/[.!?]+$/,'').replace(/sub[- ]phase/g,'subphase');
    const routeName=q.normalize('NFD').replace(/[\u0300-\u036f]/g,'');
    if (/^(?:(?:please |take me (?:through|along|on) |guide me through |walk me through |follow |start |begin |open |the )+)(?:(?:matias(?: de e?stefano)?|de e?stefano)(?:['’]s)?(?: (?:nile|egyptian))? (?:path|route|course|journey)|nile (?:path|route|journey)(?: with matias(?: de e?stefano)?)?)$/.test(routeName)) {
        teach('10.1');return true;
    }
    q=q.replace(/\b(first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|eleventh) (phase|subphase)\b/g,'$2 $1');
    q=q.replace(/\b(one|two|three|four|five|six|seven|eight|nine|ten|eleven|first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|eleventh)\b/g,w=>numbers[w]);
    q=q.replace(/(\d) point (\d)/g,'$1.$2');
    const match=q.match(/^(?:(?:please |can you |could you |initiate me into |guide me through |i am ready for |i want to |i'd like to |let's |take me (?:to |into )?|go to |begin |start |show me |open |continue (?:to )?|jump to |enter |the )*)(?:phase|lesson|step)\s+(\d+)(?:\s*(?:\.|,?\s*(?:subphase|step|lesson|part))\s*(\d+))?$/);
    if(match){
        const id=Number(match[1])+'.'+Number(match[2]||1);
        teach(valid(id)?id:(current||'1.1'),valid(id)?'':'That lesson is outside this roadmap. Choose a phase from the outline.');
        return true;
    }
    if(/^(?:(?:take me (?:to |into )?|go to |start |open |show me |the )*)subphase (\d+)$/.test(q)){
        const id=(current||'1.1').split('.')[0]+'.'+Number(q.match(/\d+$/)[0]);
        teach(valid(id)?id:current||'1.1',valid(id)?'':'Choose a lesson listed in this phase.');return true;
    }
    if(/^(?:(?:please |take me through |show me |start |begin |resume |open |the |my |guided |initiation )*(?:path|roadmap|course)|resume|where did i leave off)$/.test(q)){
        teach(current||'1.1');return true;
    }
    if(current && /^(?:(?:take me (?:to |into )?|go to |the |please )*)(next|previous) (phase|lesson|step|subphase)$|^(next|continue|go back)$/.test(q)){
        const direction=/previous|go back/.test(q)?-1:1;
        const dest=q.endsWith(' phase')?(Number(current.split('.')[0])+direction)+'.1':lessons[lessons.findIndex(s=>s.id===current)+direction]?.id;
        teach(valid(dest)?dest:current,valid(dest)?'':direction>0?'You are at the end of the guided path.':'You are at the beginning of the path.');return true;
    }
    return false;
}
by('pathTab').onclick=by('beginPath').onclick=()=>teach(current||'1.1');
if(current)by('beginPath').textContent='Resume the guided path';
if(location.hash==='#path')teach(current||'1.1');
const linkedLesson = location.hash.match(/^#lesson-(\d+\.\d+)$/)?.[1] || new URLSearchParams(location.search).get('lesson');
if (valid(linkedLesson) && !focus) teach(linkedLesson);
