"""A single conversational guide grounded in the current exercise and its sources."""
import json
import re
from pathlib import Path

from comparisons import SOURCES

PRACTICES=json.loads(Path(__file__).with_name('practices.json').read_text())

def practice_for(lesson):
    p=PRACTICES.get(lesson['id'])
    for room in ROOMS.values():
        if room['lesson']==lesson['id']:
            return dict(title=room['name'],opening=room['aim'],hypothesis=room['prediction'],measure=room['metric'],a=room['stations'][0]['act'],b=room['compare'],lineage=room['basis']+' '+room['mechanism'],rival=room['alternative'],sourceKeys=room['sources'])
    if p:
        return p
    return {
        'title':lesson['title'], 'opening':'I’ll help you try this lesson as a small personal experiment. We can adapt the question before we begin.',
        'hypothesis':'Following the sequence will give me a clearer account of what changes in the scene than an undirected first reading.',
        'measure':'Clarity of what changed, from 0 (I could name nothing) to 10 (I could reconstruct the sequence).',
        'a':lesson['practice'],
        'b':'Use the same picture, passage or diagram for the same amount of time. Follow it in an order you choose. Then describe what changed in one sentence.',
        'lineage':lesson['context'], 'rival':'Learning the material on the first pass can affect the next pass. Try the order reversed on a different occasion.'}

def library_for(lesson):
    p=practice_for(lesson)
    refs=[[SOURCES[k]['Title'],SOURCES[k]['Read'],SOURCES[k]['Local file']] for k in p.get('sourceKeys',[])]
    return list({s[1]:s for s in lesson['sources']+refs}.values())

def speaker_note():
    return ('Speak as the Keeper, one contemporary guide who draws from the archive. Address the participant as you. '
            'When they ask to practice, give one action and wait for their observation. '
            'When they ask for a theory, propose a specific mechanism, a competing explanation and a comparison they can actually make. '
            'Give priority to their question and their own recorded words. Never invent a sensation, agreement or outcome for them. '
            'Use sources to ground a rite without taking turns impersonating authors.')

def session_question(q, lesson, state):
    """Only participant-submitted fields enter the prompt, at the point of asking."""
    p=practice_for(lesson)
    refs=library_for(lesson)
    stage=state['stage']
    guide_text=state.get('instruction','') or p['opening']
    source_rows=[dict(id=0,title=t,kind='Practice source',body='Source for '+lesson['title']+'.',url=url,local=local,extra='') for t,url,local in refs[:8]]
    text=q.casefold()
    if re.search(r'\b(pause|overwhelm\w*|uncomfortable|afraid|dizzy|stop)\b',text):
        return 'Pause here. Set the image aside, feel the surface supporting you and look around the room. You can leave this session where it is. If you return, I’ll keep your place.',[]
    key=state.get('room')
    if stage in ('working','workingClose') and key in WORKINGS:
        working=WORKINGS[key]
        if re.search(r'what.*(?:carry|brought forward|last working)|remind me.*(?:last|previous)',text):
            previous=state.get('previous','').strip()
            return ('Your words from the working: “'+previous+'.”' if previous else 'This is the place to begin. Give me the question you brought to the wall.'),[]
        if re.search(r'(?:how|when).*(?:ready|move on|go deeper)|repeat the working',text):
            return ('You can stay with this threshold. Repeat the inward act once and keep your first account intact. '+working['inward']+' When you can name what changed or stayed the same, you can close for today.'),[]
        if re.search(r'purpose|what.*(?:learning|practicing|practising)|why.*(?:this|here)',text):
            return working['capacity']+' '+guide_text,[]
        if re.search(r'ancient|historic|source|translated|who wrote|invent|where.*come from',text):
            for source_key in working.get('sourceKeys',[]):
                ref=SOURCES[source_key]
                source_rows.insert(0,dict(id=0,title=ref['Title'],kind='Ritual source',body=ref['Observation'],url=ref['Read'],local='',extra=''))
            return working['lineage'],source_rows
        if re.search(r'nothing|quiet|silence|no image|no answer|no vision',text):
            return working['quiet'],[]
        if re.search(r'distract|wander|scattered|lost my place',text):
            return working['tangled'],[]
        if re.search(r'what.*(?:mean|received)|interpret|was (?:it|that) real|was (?:it|that) (?:a god|shu)',text):
            observed=state.get('observations','').strip()
            lead=('You recorded “'+observed[:220]+'.” ') if observed else 'Keep the first impression in your own words. '
            return lead+working['discern'],[]
        if re.search(r'what.*(?:say|speak)|words of (?:the|my) (?:rite|invocation)',text):
            return working['utterance'],[]
        if re.search(r'next|repeat|what do i do|lead me|guide me|walk me through',text):
            return guide_text,[]
    if key=='dendera' and stage=='pass' and re.search(r'which (?:sign|figure)|where.*(?:aim|point)',text):
        return guide_text,[]
    if key=='dendera' and re.search(r'\b(sound|bell|rattle|sistrum|return cue)\b',text):
        return ('Engle gives sound a role in finding the way back. In this room I use one quiet cue at the end of the interval. Choose a bell or a rattle and use the same sound on both passes. If you want to test the sound itself, keep the sign fixed on a separate run.'),source_rows
    if key in ROOMS and re.search(r'\b(lamps?|lighting|brightness|illumination|glare)\b',text) and not re.search(r'ancient|historical|inscription|text says|source',text):
        if key=='dendera':
            return ('Keep the whole plate dimly visible. Aim one steady patch at the assigned sign. Mark the two aim points, match the spot width and brightness, and keep the lamp out of your sightline. Remove the marked setup key before entering.'),source_rows
        return ('Use the lamps to light the face of the print evenly. From your viewing mark, move a lamp until glare and hard shadows clear the printed signs. '
                'Mark both lamp positions and keep their brightness fixed through every pass. This is my lighting control for your reconstruction.'),[]
    if key in ROOMS and re.search(r'from (?:my|a|the) chair|stay seated|remain seated|do this seated|without standing|wheelchair',text):
        seats={
            'dendera':'Face the unmarked zodiac from one chair. Place both signs within an easy gaze and mark the chair legs. Move the light between signs while the seat stays fixed.',
            'mendes':'Set your chair north of the open face, looking south into the recess. Place the photograph at your seated eye height. Keep the chair on that mark when the surround comes off.',
            'address':'For the intact relief, sit opposite the recess. For the cut-card trials, mark a chair position equally distant from the center and side mounts. Turn toward each assigned card from that seat.',
            'kom':'Place the pouring scene where it meets your gaze on one side and the niche where you can see it after a comfortable head turn. Keep the mounting height level with your seated eyes.',
            'qv':'Set the chair inside the angle of the two walls. Face the queen, turn toward the corner gate, then look along the next wall to the second gate. Keep both turns within a comfortable range.',
            'solar':'Place the disk, line and figures together in your seated field of view. Mark the chair legs and exchange the two sheets at the same height.'}
        return seats[key],source_rows
    if state.get('room') in ROOMS and re.search(r'\b(stream|address|database|chip|information|mechanism)\b',text):
        room=ROOMS[state['room']]
        return room['mechanism']+' '+room['address'],source_rows
    if state.get('room') in ROOMS and re.search(r'where.*(?:put|mount|stand)|orient|layout|position|how.*(?:arrange|set up)',text):
        return ROOMS[state['room']]['layout'],source_rows
    if re.search(r'what.*(?:do next|do now)|next step|repeat.*(?:instruction|step)|walk me through|what do i do',text):
        return guide_text,[]
    if re.search(r'who|source|where.*come from|ancient|invent|reconstruct',text) and not re.search(r'what if|why|how',text):
        return p['lineage'],source_rows
    if re.search(r'nothing|no difference|felt the same|didn.t feel',text):
        return 'Write down exactly that, even if you expected something vivid. Use the same scoring rule on the next pass. An unchanged experience belongs in your record.',[]
    if re.search(r'what.*(?:show|prove)|confound|chance|other explanation|validate|what would count',text) and stage!='before':
        return p['rival']+' I would compare another complete run with the same prediction before revising it.',source_rows
    return None,source_rows

WORKINGS=json.loads(Path(__file__).with_name('workings.json').read_text())
ROOMS=json.loads(Path(__file__).with_name('rooms.json').read_text())
BASS_TRAILS=[
    ['Light selects a sign, sound marks the return · Third Eye Drops, 53:28','https://www.youtube.com/watch?v=LBlrOxqRzoc&t=3208s','Engle’s clearest account of the two distinct operations. Phase 5.9 puts his Dendera proposal into a physical room.'],
    ['How Engle describes a receiver · Matt Beall interview, 56:06','https://www.youtube.com/watch?v=vXmE_PSHEzY&t=3366s','Asked what a download means, Engle uses a Gothic cathedral and inner knowing to explain his proposal.'],
    ['Burial imagery as directions for contact · Engle, 1:12:13','https://www.youtube.com/watch?v=ruVJE9po3-U&t=4333s','Engle describes imagery as directions for contact and access to inherited information. The specific eye/ear trial is the Keeper’s synthesis.'],
    ['Receiving knowledge · Mendes, 1:06','https://www.youtube.com/watch?v=ihy1HbvatlU&t=66s','Engle proposes that a shrine could act as a receiver. The surviving north-facing shrine in the southwest part of the Mendes court is attributed to Shu.'],
    ['The Mendes court · Zecchi, fig. III.14','https://www.sidestone.com/openaccess/9789088907951.pdf#page=83','The four shrines have distinguishable positions and divine recipients. The court plan supplies a concrete analogy for multiple addresses.'],
    ['Different rooms, different responses · Osireion, 28:13','https://www.youtube.com/watch?v=Ol9r7YqRMPI&t=1693s','Engle reports 68–137 Hz for larger chambers and 114–137 Hz for side chambers. His own plan concerns architectural locations. No measured glyph-to-frequency table is supplied.'],
    ['Measured temple acoustics · Dendera research project','https://www.ircam.fr/en/research/projects/144','The Dendera work provides a way to distinguish an acoustic property of a room from the reported experience of a person in it.']]
def room_data():
    result={}
    for key,room in ROOMS.items():
        sources=[[SOURCES[k]['Title'],SOURCES[k]['Read'],SOURCES[k]['Observation']] for k in room['sources']+WORKINGS[key].get('sourceKeys',[])]
        result[key]=dict(room,readings=sources)
    return {'rooms':result,'trails':BASS_TRAILS,'workings':WORKINGS}
