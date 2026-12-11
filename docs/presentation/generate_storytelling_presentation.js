const fs = require('node:fs');
const path = require('node:path');
const { createRequire } = require('node:module');

const root = path.resolve(__dirname, '../..');
const modulePath = require.resolve(path.join(root, 'data/phase8-1-presentation/node_modules/pptxgenjs'));
const PptxGenJS = require(modulePath);
const JSZip = createRequire(modulePath)('jszip');
const deck = new PptxGenJS();
deck.layout = 'LAYOUT_WIDE';
deck.title = 'MarketPulse AI';
deck.subject = 'From Financial News to Agentic Market Intelligence';
deck.author = 'Zouhairi Youness';
deck.lang = 'en-US';

const C = {
  navy:'061325', ink:'152945', blue:'146AF2', blueText:'1255B6', cyan:'00C5EE',
  white:'FFFFFF', paper:'F5F8FC', pale:'EAF2FF', rule:'CDDBEC', slate:'425778',
  faint:'E9EFF7', muted:'7388A3', light:'BFD0E7', darkLine:'304766',
  green:'087451', red:'A32640', gray:'53647B', softGreen:'E4F4ED', softRed:'FCECF0',
};
const font = 'Arial';
const X = .66;
const W = 12.01;
const capture = 'docs/rapport/captures';
const figures = 'data/phase7-evaluation/figures';
const picture = {
  brand:'frontend/public/brand/icon-299.png', faculty:'docs/academic/assets/fsbm_logo.png',
  opening:capture+'/08_historical_analysis/historical_market_analysis.png',
  trace:capture+'/08_historical_analysis/historical_agent_execution.png',
  graph:capture+'/04_orchestration_agentique/08b_graphe_langgraph_current.png',
  confusion:figures+'/finbert_confusion_matrix.png',
  validation:figures+'/qwen3_validation_outcomes.png',
  grounding:figures+'/qwen3_factual_grounding.png',
  cache:figures+'/cache_performance_comparison.png',
};
const research = 'How can an AI agent turn financial news into useful and reliable market sentiment analysis?';
const pages = [];
const main = [];

function text(s, value, x, y, w, h, style = {}) {
  s.addText(value,{x,y,w,h,fontFace:font,fontSize:22,color:C.ink,margin:0,valign:'middle',...style});
}
function box(s,x,y,w,h,fill,line=fill) {
  s.addShape(deck.ShapeType.rect,{x,y,w,h,fill:{color:fill},line:{color:line,width:.75}});
}
function segment(s, a, b, {color=C.blueText, dash=false, arrow=false, width=1.5}={}) {
  if (a[0]===b[0] && a[1]===b[1]) return;
  const reverse=a[0]>b[0] || (a[0]===b[0] && a[1]>b[1]);
  const line={color,width};
  if (dash) line.dashType='dash';
  if (arrow) line[reverse?'beginArrowType':'endArrowType']='triangle';
  s.addShape(deck.ShapeType.line,{x:Math.min(a[0],b[0]),y:Math.min(a[1],b[1]),
    w:Math.abs(a[0]-b[0]),h:Math.abs(a[1]-b[1]),flipV:(b[0]-a[0])*(b[1]-a[1])<0,line});
}
function pathLine(s, points, options={}) {
  for (let i=1;i<points.length;i++) segment(s,points[i-1],points[i],{...options,arrow:i===points.length-1});
}
function rule(s,x,y,w,color=C.rule) {
  segment(s,[x,y],[x+w,y],{color,width:.85});
}
function kicker(s,value,x,y,w,color=C.blueText) {
  text(s,value.toUpperCase(),x,y,w,.21,{fontSize:12,bold:true,color,charSpacing:1.8});
}
function lead(s,value,y=1.48,w=W) {
  text(s,value,X,y,w,.55,{fontSize:24,color:C.slate});
}
function label(s,value,x,y,w,h,{fill=C.pale,color=C.ink,size=19,align='center'}={}) {
  box(s,x,y,w,h,fill);
  text(s,value,x+.09,y+.03,w-.18,h-.06,{fontSize:size,bold:true,color,align});
}
function flow(s,labels,x,y,w,h=.88,size=20) {
  const gap=.29;
  const bw=(w-(labels.length-1)*gap)/labels.length;
  labels.forEach((value,i)=>{
    const left=x+i*(bw+gap);
    label(s,value,left,y,bw,h,{size,fill:i===labels.length-1?C.navy:C.pale,
      color:i===labels.length-1?C.white:C.ink});
    if(i) pathLine(s,[[left-gap+.035,y+h/2],[left-.035,y+h/2]]);
  });
}
function caption(s,value,x=X,y=6.56,w=W) {
  text(s,value,x,y,w,.31,{fontSize:13,color:C.slate});
}
function pair(s,title,copy,x,y,w,color=C.blueText) {
  text(s,title,x,y,w,.48,{fontSize:24,bold:true,color});
  text(s,copy,x,y+.63,w,1.00,{fontSize:23,color:C.ink,valign:'top'});
}
function measure(s,value,detail,x,y,w,color=C.blueText) {
  text(s,value,x,y,w,.78,{fontSize:45,bold:true,color});
  text(s,detail,x,y+.85,w,.42,{fontSize:19,color:C.slate});
}
function png(s,relative,x,y,w,h) {
  const file=path.join(root,relative);
  const bytes=fs.readFileSync(file);
  const ratio=bytes.readUInt32BE(16)/bytes.readUInt32BE(20);
  const width=Math.min(w,h*ratio),height=width/ratio;
  s.addImage({path:file,x:x+(w-width)/2,y:y+(h-height)/2,w:width,h:height,altText:path.basename(file)});
}
function table(s,heads,rows,x,y,widths,rowH=.56,size=16) {
  s.addTable([heads.map(value=>({text:value,options:{fill:C.navy,color:C.white,bold:true}})),...rows],
    {x,y,w:widths.reduce((a,b)=>a+b,0),h:rowH*(rows.length+1),colW:widths,rowH,
      fontFace:font,fontSize:size,color:C.ink,fill:C.white,valign:'middle',autoPage:false,
      margin:[.06,.12,.06,.12],border:{pt:.75,color:C.rule}});
}

// The same coordinates are used whenever a component returns to the map.
const map = {
  gdelt:[.72,4.12,1.80,.58,'GDELT'],
  sec:[.72,4.91,1.80,.58,'SEC EDGAR'],
  history:[.72,5.70,1.80,.58,'Historical data'],
  prep:[3.10,4.91,1.97,.58,'Prepare data'],
  sqlite:[5.67,4.91,1.66,.58,'SQLite'],
  graph:[5.35,3.74,2.30,.58,'LangGraph'],
  fin:[7.97,4.12,1.94,.58,'FinBERT'],
  qwen:[7.97,5.70,1.94,.58,'Qwen3\nvia Ollama'],
  check:[10.61,5.70,2.01,.58,'Validation'],
  api:[10.61,4.91,2.01,.58,'FastAPI'],
  ui:[10.61,4.12,2.01,.58,'Dashboard'],
};
const routes = [
  {id:'news',keys:['gdelt','prep'],p:[[2.55,4.41],[2.80,4.41],[2.80,5.08],[3.06,5.08]]},
  {id:'filing',keys:['sec','prep'],p:[[2.55,5.20],[3.06,5.20]]},
  {id:'archive',keys:['history','prep'],p:[[2.55,5.99],[2.80,5.99],[2.80,5.32],[3.06,5.32]]},
  {id:'stored',keys:['prep','sqlite'],p:[[5.10,5.20],[5.63,5.20]]},
  {id:'read',keys:['sqlite','graph'],control:true,p:[[6.50,4.88],[6.50,4.35]]},
  {id:'collect',keys:['graph','gdelt'],control:true,p:[[5.31,4.03],[3.43,4.03],[3.43,3.86],[1.62,3.86],[1.62,4.08]]},
  {id:'score',keys:['graph','fin'],control:true,p:[[7.68,4.03],[8.93,4.03],[8.93,4.08]]},
  {id:'prediction',keys:['fin','sqlite'],p:[[7.94,4.41],[7.54,4.41],[7.54,5.08],[7.37,5.08]]},
  {id:'generate',keys:['graph','qwen'],control:true,p:[[7.55,4.35],[7.55,5.99],[7.93,5.99]]},
  {id:'draft',keys:['qwen','check'],p:[[9.94,5.99],[10.57,5.99]]},
  {id:'request',keys:['api','graph'],control:true,p:[[10.57,5.10],[10.26,5.10],[10.26,3.91],[7.68,3.91]]},
  {id:'metrics',keys:['sqlite','api'],p:[[7.36,5.28],[10.57,5.28]]},
  {id:'report',keys:['check','api'],p:[[11.62,5.67],[11.62,5.53]]},
  {id:'display',keys:['api','ui'],p:[[11.62,4.88],[11.62,4.74]]},
];
const stage = {
  sources:['gdelt','sec'],
  prepared:['gdelt','sec','prep','sqlite'],
  classifier:['gdelt','sec','prep','sqlite','fin'],
  controller:['gdelt','sec','prep','sqlite','fin','graph'],
  writer:['gdelt','sec','prep','sqlite','fin','graph','qwen'],
  grounded:['gdelt','sec','prep','sqlite','fin','graph','qwen','check'],
  archived:['gdelt','sec','prep','sqlite','fin','graph','qwen','check','history'],
  full:Object.keys(map),
};
function architecture(s, visible, active, activeRoutes=[]) {
  rule(s,X,3.52,W);
  kicker(s,'The system so far',X,3.59,2.7);
  for(const route of routes.filter(r=>r.keys.every(key=>visible.includes(key)))) {
    const featured=activeRoutes.includes(route.id);
    pathLine(s,route.p,{color:featured?C.blueText:C.muted,dash:route.control,width:featured?2.4:1.0});
  }
  for(const id of visible) {
    const [x,y,w,h,value]=map[id];
    const featured=active.includes(id);
    const fill=featured?(id==='graph'?C.navy:C.blueText):(id==='graph'?C.pale:C.faint);
    const color=featured?C.white:(id==='graph'?C.blueText:C.slate);
    label(s,value,x,y,w,h,{fill,color,size:17});
  }
  if (visible.includes('graph')) {
    segment(s,[.72,6.54],[1.07,6.54],{color:C.blueText});
    text(s,'Data',1.18,6.39,.80,.30,{fontSize:12,color:C.slate});
    segment(s,[2.05,6.54],[2.44,6.54],{color:C.blueText,dash:true});
    text(s,'Workflow control',2.55,6.39,1.80,.30,{fontSize:12,color:C.slate});
  }
}

function clock(seconds) {
  return Math.floor(seconds/60)+':'+String(seconds%60).padStart(2,'0');
}
function addSlide({title,section,number,source,notes,seconds,dark=false,cover=false,fade=false},draw) {
  const s=deck.addSlide();
  s.background={color:dark?C.navy:C.paper};
  if(!cover) {
    kicker(s,section,X,.33,11,dark?C.cyan:C.blueText);
    text(s,title,X,.66,W,.70,{fontSize:title.length>51?32:37,bold:true,color:dark?C.white:C.ink});
  }
  draw(s);
  rule(s,X,7.035,W,dark?C.darkLine:C.rule);
  text(s,source,X,7.10,11.22,.21,{fontSize:10,color:dark?C.light:C.slate});
  text(s,number,12.10,7.075,.57,.25,{fontSize:13,bold:true,align:'right',color:dark?C.cyan:C.blueText});
  s.addNotes(['Estimated speaking time '+clock(seconds)+'.', ...notes]);
  pages.push({fade});
}
function story(title, section, beats, question, takeaway, next, source, options={}) {
  const logical=main.length+1;
  const number=String(logical).padStart(2,'0');
  main.push({logical,title,question,takeaway,next,seconds:beats.reduce((sum,b)=>sum+b[0],0),physical:beats.length});
  beats.forEach(([seconds,script,draw],i)=>addSlide({title,section,number,source,seconds,
    notes:[script,i<beats.length-1?'Press Next to reveal the next step on this slide.':next],
    fade:i>0 || Boolean(options.fade),dark:options.dark,cover:options.cover},draw));
}
function appendix(letter,title,source,notes,draw) {
  addSlide({title,section:'Technical appendix '+letter,number:letter,source,seconds:0,
    notes:['Use this backup slide only if asked.',notes]},draw);
}

story('MarketPulse AI','',[[35,
  'Financial news is everywhere. But understanding what it means is not always easy. In this project, we take news about a company and turn it into a result we can explain. I will show the problem, how the system makes decisions, and what our tests tell us.',s=>{
    box(s,X,.70,2.32,1.22,C.white);
    png(s,picture.faculty,X+.12,.79,2.08,1.03);
    text(s,"Faculty of Sciences Ben M'Sik\nMaster of Excellence in Artificial Intelligence",3.23,.75,8.95,1.10,
      {fontSize:17,color:C.light});
    kicker(s,'Academic project defense',X,2.40,8,C.cyan);
    text(s,'MarketPulse AI',X,2.77,9.7,1.00,{fontSize:61,bold:true,color:C.white});
    text(s,'From Financial News to Agentic Market Intelligence',X,3.96,9.31,.75,{fontSize:25,color:C.light});
    png(s,picture.brand,10.31,2.70,2.05,2.05);
    rule(s,X,5.24,W,C.darkLine);
    text(s,'Zouhairi Youness',X,5.58,5.70,.52,{fontSize:23,bold:true,color:C.white});
    text(s,'Professor Chemlal Yman',X,6.13,6,.36,{fontSize:18,color:C.light});
    text(s,'2026–2027',9.50,5.59,3.15,.52,{fontSize:23,bold:true,color:C.white,align:'right'});
  }]],'What problem are we solving?','Make financial news easier to interpret and check.',
  'First, where does the information come from?', "Faculty of Sciences Ben M'Sik · Master’s project defense",{cover:true,dark:true});

story('Where Does Financial Information Come From?','The problem',[[50,
  'A company can appear in a news headline, in its own press release, or in an official filing. These sources tell us different things. Each can be useful, but we need to know what the source actually says and when it was published. We start by asking a simple research question.',s=>{
    text(s,research,X,1.62,11.7,1.08,{fontSize:28,bold:true});
    const categories=[['Financial news','What publishers report'],['Company announcements','What the company says'],['Official filings','What the company discloses']];
    categories.forEach(([name,detail],i)=>{
      const x=X+i*4.06;
      rule(s,x,3.38,3.83,C.blueText);
      text(s,name,x,3.65,3.83,.74,{fontSize:24,bold:true});
      text(s,detail,x,4.52,3.83,.69,{fontSize:20,color:C.slate});
    });
  }]],'What kinds of evidence are available?','Different sources provide different kinds of evidence.',
  'How can we collect them in one place?', 'Project research question · source categories');

story('How Do We Collect Financial Information?','The evidence',[[55,
  'GDELT helps us find news headlines, links and source information. SEC EDGAR gives us official filing metadata, like the form and filing date. Those two sources help in different ways. Our SEC records are context. The application does not score the filing metadata as headline sentiment.',s=>{
    pair(s,'GDELT','Find news headlines and source links.',X,1.69,5.63);
    pair(s,'SEC EDGAR','Read official filing metadata for context.',6.87,1.69,5.63);
    architecture(s,stage.sources,['gdelt','sec']);
  }]],'How can one system use news and disclosures?','GDELT supplies headlines. EDGAR supplies filing context.',
  'Now that we have sources, what do we want to understand in a headline?', 'GDELT DOC API · SEC EDGAR submissions',{fade:true});

story('What Are We Trying to Understand?','The evidence',[[60,
  'Financial sentiment is the tone a headline expresses. Here are three invented examples. Raising an outlook sounds positive. Cutting guidance sounds negative. Giving the date for a results call is usually neutral. We are describing the tone in selected news about a company. We did not test a model for predicting prices.',s=>{
    const samples=[['Positive','Company raises its sales outlook',C.green],
      ['Negative','Company cuts its earnings forecast',C.red],['Neutral','Company sets a date for results',C.gray]];
    samples.forEach(([tag,line,color],i)=>{
      const y=2.01+i*1.02;
      rule(s,X,y-.14,W);
      text(s,tag,X,y,2.26,.65,{fontSize:24,bold:true,color});
      text(s,line,3.15,y,9.32,.65,{fontSize:24});
    });
    caption(s,'Illustrative headlines. The task is to label tone in selected news.',X,5.69);
  }]],'What should the system read from a headline?','The model labels the tone in selected financial news.',
  'Which of the documents we collect can we actually use?', 'Illustrative examples · FinBERT class names');

story('Can We Analyze Every Document?','The evidence',[[75,
  'Some stories are about the wrong company. Others repeat a headline we already have, or fall outside the time window. We keep publication and observation dates separate. In live mode, a record can use a documented time fallback if the publication date is missing. Historical mode uses the original publication date. We store the prepared data in SQLite. Ten scored documents is our coverage target. It is a warning threshold, not proof that the sample is reliable.',s=>{
    flow(s,['Raw records','Company match','Time window','Remove duplicates','Eligible text'],X,1.83,W,.73,17);
    caption(s,'Coverage target: ten scored documents.',X,2.80);
    architecture(s,stage.prepared,['prep','sqlite'],['news','filing','stored']);
  }]],'Which documents should reach the model?','Screen for company, time, duplicates and usable text.',
  'We now have cleaner evidence. How can a machine understand its tone?', 'Collection and SQLite · ten-document coverage heuristic',{fade:true});

story('Can a Machine Read Financial Sentiment?','The models',[[65,
  'The same word can mean different things. Cutting costs may sound good. Cutting a sales forecast can sound bad. FinBERT is a pretrained model for financial text. It reads the words around that term and predicts one of three labels. We can run it on a local CPU with the published weights. We did not train a model ourselves.',s=>{
    text(s,'“Company cuts costs”',X,1.77,5.75,.58,{fontSize:25,bold:true,color:C.green});
    text(s,'“Company cuts its forecast”',6.85,1.77,5.77,.58,{fontSize:25,bold:true,color:C.red});
    caption(s,'Same word, different financial meaning. Examples are illustrative.',X,2.55);
    architecture(s,stage.classifier,['fin'],['prediction']);
  }]],'Why use FinBERT?','Financial context can change the label.',
  'Let us follow one real prediction from the project.', 'ProsusAI/finbert · pretrained financial classifier',{fade:true});

story('How Does FinBERT Make a Prediction?','The models',[[95,
  'The tokenizer turns text into token IDs. FinBERT reads those tokens and returns three numbers called logits. Softmax turns them into probabilities that add to one. This is a real saved NVIDIA prediction. Neutral is highest, so it is the label and gives the confidence. To get the score, subtract the negative probability from the positive probability. The score is about plus 0.139, even though the label is neutral. Confidence is the model’s strongest probability on this example. Accuracy is measured on a set of labeled examples.',s=>{
    flow(s,['Headline','Tokenizer','FinBERT','Logits','Softmax','Probabilities'],X,1.74,W,.71,18);
    kicker(s,'Saved NVIDIA prediction',X,2.92,5.75);
    [['Positive',.192318,C.green],['Negative',.053411,C.red],['Neutral',.754271,C.gray]].forEach(([tag,p,color],i)=>{
      const y=3.43+i*.64;
      text(s,tag,X,y,1.42,.39,{fontSize:18,bold:true,color});
      box(s,2.08,y+.11,3.16,.19,C.rule);
      box(s,2.08,y+.11,3.16*p,.19,color);
      text(s,p.toFixed(6),5.34,y,1.08,.40,{fontSize:16,align:'right'});
    });
    rule(s,6.84,3.26,5.80);
    text(s,'Label = highest probability\nNeutral',6.84,3.44,5.80,.68,{fontSize:20,bold:true});
    text(s,'Confidence = max probability = 0.754271',6.84,4.30,5.80,.49,{fontSize:18});
    text(s,'Score = P(positive) − P(negative) = +0.138907',6.84,4.90,5.80,.71,{fontSize:18});
  }]],'Where do the label, score and confidence come from?','The probabilities support three distinct outputs.',
  'This works for a headline. What happens when the evidence is missing or already scored?', 'Phase 7.3 saved prediction · record fe784728…');

story('Is a Sentiment Classifier Enough?','The decisions',[[55,
  'FinBERT works when we give it eligible text. It does not decide whether we already have scores or whether a source is safe to call again. It also does not decide what to do when very little evidence exists. Those decisions belong to the workflow. The model and the workflow solve different problems.',s=>{
    label(s,'FinBERT reads a headline',X,2.24,4.41,.92,{fill:C.navy,color:C.white,size:23});
    pathLine(s,[[5.20,2.70],[5.75,2.70]]);
    text(s,'The application still has to decide',6.02,1.92,6.58,.71,{fontSize:27,bold:true});
    ['Do we already have scores?','What if the source fails?','What if there is too little news?'].forEach((q,i)=>{
      const y=2.94+i*.65;
      rule(s,6.02,y-.11,6.58);
      text(s,q,6.02,y,6.56,.53,{fontSize:23});
    });
    caption(s,'Classification needs text. The application needs a way to choose its next step.',X,6.18);
  }]],'What work remains after classification?','The application must respond to the evidence it has.',
  'Should we always run every step, or decide what is needed first?', 'Design motivation · classification and orchestration');

story('Why Not Use a Fixed Pipeline?','The decisions',[[60,
  'A fixed pipeline would collect, score and write each time. That is simple, but sometimes the work is already done. Our workflow looks at the current evidence first. It can reuse a score, score missing text, ask for more news if allowed, or stop when the evidence is empty. This is a design comparison. We did not benchmark a second full pipeline.',s=>{
    kicker(s,'Same steps every time',X,1.82,6);
    flow(s,['Collect','Score','Generate'],X,2.20,W,.75,21);
    kicker(s,'Steps depend on the evidence',X,3.54,7);
    flow(s,['Inspect the state','Choose what is needed','Run or stop'],X,3.94,W,.84,21);
    caption(s,'Examples: reuse scores, score missing text, or collect if allowed.',X,5.57);
  }]],'Can we skip work that has already been done?','Inspection lets the workflow choose a useful action.',
  'LangGraph gives us a way to make those rules visible.', 'Conceptual comparison · no fixed-pipeline benchmark');

function branch(s,reveal) {
  lead(s,'State is what we know. Nodes are actions. Conditional edges are rules.',1.46);
  label(s,'Inspect state',X,2.26,2.37,.62,{fill:C.navy,color:C.white,size:20});
  if (reveal) {
    const choices=[['Reuse scores',3.38],['Score missing text',6.48],['Collect if allowed',9.58]];
    pathLine(s,[[3.07,2.57],[3.34,2.57]]);
    pathLine(s,[[3.17,2.57],[3.17,3.06],[7.72,3.06],[7.72,2.91]],{dash:true});
    pathLine(s,[[7.72,3.06],[10.82,3.06],[10.82,2.91]],{dash:true});
    choices.forEach(([value,x])=>label(s,value,x,2.26,2.90,.62,{size:18}));
  } else {
    text(s,'Check available news, stored scores and collection rules.',3.46,2.21,8.98,.76,{fontSize:22});
  }
  architecture(s,stage.controller,reveal?['graph','sqlite','fin']:['graph'],reveal?['read','score','collect']:['read']);
}
story('How Does the Workflow Decide?','The decisions',[
  [35,'LangGraph starts by checking the state. State means what the system knows about this request, including the evidence and saved scores. A node is an action, like checking data or scoring text. A conditional edge is a rule that sends us to the next action. Now we can show the choices.',s=>branch(s,false)],
  [55,'If scores exist, the workflow can reuse them. If eligible text is missing a score, the workflow can call FinBERT. If collection is allowed and coverage is low, it can collect. Automatic mode has a limit of one initial round and one eligible GDELT follow-up. Cached-only mode sends no collection requests. These are rules we wrote. The language model does not choose the route.',s=>branch(s,true)],
], 'How does the system pick a next step?', 'LangGraph reads the state and follows preset rules.',
  'Once we have sentiment results, how can we explain them to a user?', 'Final workflow · simplified decision paths',{fade:true});

story('We Have Numbers. What Do They Mean?','The models',[[55,
  'These are the real label counts from our historical NVIDIA sample. They show the tone of the selected evidence, but do not tell the reader which themes appear in the headlines. Qwen3 can write a short explanation from titles, labels and limits. The backend shows the exact numbers separately. FinBERT classifies, LangGraph coordinates, and Qwen3 writes the report.',s=>{
    [['4','Positive',C.green],['13','Negative',C.red],['14','Neutral',C.gray]].forEach(([val,detail,color],i)=>
      measure(s,val,detail,X+i*2.10,1.69,1.95,color));
    text(s,'Qwen3 explains what the selected headlines say.',7.00,1.79,5.57,1.05,{fontSize:24,bold:true});
    architecture(s,stage.writer,['qwen'],['generate']);
  }]],'How do we explain the sentiment results?', 'Qwen3 writes a readable explanation from selected evidence.',
  'Can we run this model on a laptop without paying for an API?', 'Phase 7.3 recorded NVIDIA sentiment counts',{fade:true});

story('Why Run Qwen3 Locally?','The models',[[65,
  'We wanted the project to run on a laptop without a paid inference service. Ollama runs the Qwen3 model on our machine. The 4B name refers to about four billion learned values. Quantization stores many of those values with fewer bits, which reduces model size. Temperature changes how varied the writing can be. The context limits how much the model can see, and the output limit caps how much it can write. These are settings for running a pretrained model.',s=>{
    text(s,'Qwen3 4B runs through Ollama on the laptop.',X,1.78,W,.69,{fontSize:28,bold:true});
    const settings=[['0.2','Temperature','Writing variety'],['4,096','Context tokens','Input and output'],
      ['512','Output tokens','Maximum answer'],['Q4_K_M','Quantization','Smaller weights']];
    settings.forEach(([val,term,plain],i)=>{
      const x=X+i*3.04;
      rule(s,x,3.09,2.77,C.blueText);
      text(s,val,x,3.38,2.87,.70,{fontSize:34,bold:true,color:C.blueText});
      text(s,term,x,4.25,2.84,.45,{fontSize:20,bold:true});
      text(s,plain,x,4.77,2.87,.42,{fontSize:17,color:C.slate});
    });
    caption(s,'Both models come pretrained. The project configures inference.',X,6.30);
  }]],'Why run Qwen3 through Ollama on the laptop?', 'A compact quantized model avoids paid inference.',
  'If the model can write a report, what stops it from adding information?', 'Verified application settings · Phase 7 model metadata');

story('What If Qwen3 Invents Information?','The safeguards',[[55,
  'This example is invented to show the problem. A headline can say that a company raised its outlook. If a report claims that its stock gained ten percent, the headline does not support that number. This is one kind of hallucination: the model adds information that the evidence does not support. We give Qwen3 selected titles and reference IDs, and ask it to write only from those records.',s=>{
    kicker(s,'Illustrative example',X,1.68,8);
    rule(s,X,2.17,5.62,C.blueText); rule(s,6.91,2.17,5.65,C.red);
    pair(s,'Headline','“Company raises its sales outlook.”',X,2.38,5.62);
    pair(s,'Unsupported claim','“The stock gained 10% after the announcement.”',6.91,2.38,5.65,C.red);
    box(s,X,4.88,W,.77,C.pale);
    text(s,'Evidence grounding means using the supplied records to support a claim.',X+.18,4.98,W-.36,.57,
      {fontSize:22,bold:true});
  }]],'What can go wrong when the model writes?', 'A fluent claim can go beyond the headline.',
  'What can the application check before showing a report?', 'Illustrative example · no experimental evidence quoted');

function validation(s,reveal) {
  const top=1.79, H=.57;
  const block=(value,x,w,style={})=>label(s,value,x,top,w,H,{size:18,...style});
  block('Evidence',X,1.86);
  block('Qwen3 draft',2.94,2.06);
  block('Check report',5.43,2.16,{fill:C.navy,color:C.white});
  pathLine(s,[[2.55,2.075],[2.90,2.075]]);
  pathLine(s,[[5.03,2.075],[5.39,2.075]]);
  if(reveal>=1) {
    block('Accept report',8.16,2.28,{fill:C.softGreen,color:C.green});
    pathLine(s,[[7.62,2.075],[8.12,2.075]],{color:C.green});
  }
  if(reveal>=2) {
    label(s,'Repair + check once',7.02,2.59,2.89,.57,{size:17});
    label(s,'Record failure',10.36,2.59,2.25,.57,{fill:C.softRed,color:C.red,size:17});
    pathLine(s,[[6.51,2.39],[6.51,2.875],[6.98,2.875]],{color:C.red});
    pathLine(s,[[9.94,2.875],[10.32,2.875]],{color:C.red});
    pathLine(s,[[8.47,2.56],[8.47,2.40]],{color:C.green});
  }
  caption(s,reveal<2?'Check JSON, references, number rules and limits.':'A failed report leaves the verified sentiment results available.',X,reveal<2?2.77:3.14);
  architecture(s,stage.grounded,['check'],['draft']);
}
story('How Do We Check the Generated Report?','The safeguards',[
  [25,'The model writes JSON, a format we can check. The application checks required fields, looks up the evidence IDs and keeps exact figures and required limits under its own control.',s=>validation(s,0)],
  [20,'If the draft passes, the application can show it. A valid citation still tells us only that the reference exists. We have to compare the claim with that source to know if it is supported.',s=>validation(s,1)],
  [35,'If the draft fails, we give the model the same evidence and one chance to fix it. The repair goes through the checks again. If it still fails, we save the failure and keep the verified results. In the evaluation, a draft could parse correctly and still fail the number rule.',s=>validation(s,2)],
], 'What happens when a report fails a check?', 'The graph can accept, repair once, or record a failure.',
  'These checks help when we have evidence. What if the news is hard to get?', 'Synthesis nodes · JSON, citations, number guard and one repair',{fade:true});

story('What If We Cannot Find Enough News?','The data limit',[[65,
  'GDELT sometimes limits requests, and filing metadata cannot replace useful headlines. We looked at Twitter or X, but did not establish permitted live access at zero cost. We then looked at RSS. In that check, only two NVIDIA releases passed our rules, and the other companies had none. We chose a small historical dataset so we could test a fixed set of dated news without relying on live access.',s=>{
    const steps=[['GDELT','Rate limits'],['Twitter / X','Access limits'],['RSS','Too few results'],['Historical data','Fixed evidence']];
    steps.forEach(([title,detail],i)=>{
      const x=X+i*3.04;
      rule(s,x,2.42,2.76,i===3?C.blueText:C.rule);
      text(s,title,x,2.71,2.84,.63,{fontSize:22,bold:true,color:i===3?C.blueText:C.ink});
      text(s,detail,x,3.43,2.53,.61,{fontSize:19,color:C.slate});
      if(i<3) pathLine(s,[[x+2.62,3.72],[x+3.00,3.72]],{color:C.muted});
    });
    caption(s,'Historical data gave us a repeatable way to test the same news.',X,5.26);
  }]],'What did we try when live coverage fell short?', 'A fixed dataset solves a reproducibility problem.',
  'How do we set the period and keep that evidence separate from live news?', 'Phase 7.1 Twitter/X · Phase 7.2 RSS · Phase 7.3 archive');

function windowBuild(s,results) {
  lead(s,results?'50 imported headlines. NVIDIA alone reached ten.':'Live uses a moving window. Historical uses a fixed date.',1.47);
  pathLine(s,[[1.16,2.43],[11.91,2.43]],{width:2.4});
  segment(s,[1.16,2.26],[1.16,2.57],{color:C.blueText,width:1.5});
  text(s,'Nov 7, 2026',X,2.68,2.71,.38,{fontSize:18,bold:true});
  text(s,'30 days · UTC',4.77,2.67,3.85,.38,{fontSize:18,bold:true,align:'center'});
  text(s,'Dec 6, 2026',9.20,2.68,3.43,.38,{fontSize:18,bold:true,align:'right'});
  caption(s,results?'31 NVIDIA scores · zero external news requests':'The reference date is the last included day.',X,3.08);
  architecture(s,stage.archived,results?['history','fin']:['history','prep','sqlite'],['archive','stored']);
}
story('Can We Analyze News Without Live Requests?','The data limit',[
  [35,'Historical mode uses imported news and a date that we choose. Our reference date is December 6, 2026 in UTC. The thirty-day lookback includes that day and starts on November 7. We only use the original publication date for this window. The historical records stay separate from live records.',s=>windowBuild(s,false)],
  [40,'The Webz.io sample had fifty dated headlines after filtering. Thirty-one were about NVIDIA and were eligible and scored. Apple had nine, Tesla five, Amazon three and Microsoft two, so only NVIDIA reached ten. A second import added no rows. Historical execution made zero external financial news requests, which makes this window repeatable.',s=>windowBuild(s,true)],
], 'Can the same analysis run on a fixed past window?', 'Imported evidence supports a repeatable NVIDIA analysis.',
  'Now we can follow one request through the full system.', 'Phase 7.3 demonstration · Webz.io pinned archives',{fade:true});

function fullBuild(s,step) {
  const states=[
    {tag:'Choose the window',copy:'The dashboard sends the NVIDIA request through FastAPI.',
      focus:['history','api','ui'],routes:['archive','stored','request']},
    {tag:'Run the analysis',copy:'LangGraph finds 31 stored predictions and reuses them.',
      focus:['sqlite','graph'],routes:['read','metrics']},
    {tag:'Open the saved report',copy:'Qwen3 wrote it earlier. Read it now and check the sources.',
      focus:['qwen','check','api','ui'],routes:['draft','report','display']},
  ];
  const selected=states[step];
  kicker(s,'Historical NVIDIA example',X,1.60,8);
  text(s,selected.tag,X,1.97,W,.63,{fontSize:32,bold:true,color:C.blueText});
  text(s,selected.copy,X,2.72,W,.55,{fontSize:24});
  architecture(s,stage.full,selected.focus,selected.routes);
}
story('How Does Everything Work Together?','The whole system',[
  [35,'Start with the user. We choose NVIDIA, the historical mode and a fixed window in the dashboard. FastAPI passes that request to the workflow. For this request the evidence comes from the imported records. The live sources are still part of the application, but this run does not call them.',s=>fullBuild(s,0)],
  [35,'LangGraph checks SQLite. The scores are already there, so we can read them without calling FinBERT again. The workflow prepares the totals and limits for the dashboard. The solid lines show where data goes. The dashed lines show how the workflow requests an action or reads state.',s=>fullBuild(s,1)],
  [35,'We then open a report that was saved earlier. In that earlier run, Qwen3 wrote a draft and the backend checked it. We can read those findings next to the verified figures and open the cited sources. For this demo we use the saved report, so we do not depend on another generation.',s=>fullBuild(s,2)],
], 'How do all the parts work on one request?', 'Follow a fixed NVIDIA window from the dashboard to evidence and the saved report.',
  'The pieces fit together. The next question is what the tests show.', 'Final architecture · one recorded historical scenario',{fade:true});

story('Does FinBERT Actually Work?','The results',[[80,
  'We tested FinBERT on two hundred headlines from SEntFiN, a separate dataset with human labels. Accuracy is the share of predictions that match those labels. Macro F1 gives equal weight to each of the three classes. The model got 153 examples right. Its most common mistake was calling positive news neutral, which happened 22 times. These results describe this sample. They do not tell us how the model performs on every headline.',s=>{
    png(s,picture.confusion,X,1.54,5.65,5.18);
    measure(s,'76.5%','Accuracy on 200 headlines',6.74,1.75,5.74);
    measure(s,'0.7687','Macro F1',6.74,3.13,5.74);
    text(s,'Most common error\n22 positive headlines predicted neutral',6.74,4.76,5.71,1.03,
      {fontSize:22,bold:true});
  }]],'How well did FinBERT match reference labels?', 'Accuracy was 76.5% on the selected 200 headlines.',
  'That tests the classifier. Did the workflow itself choose the right routes?', 'Phase 7 · SEntFiN 1.0 · measured confusion matrix');

story('Does the Workflow Adapt Correctly?','The results',[[65,
  'We tested five situations with an expected route for each one. In real runs, the agent reused scores, scored missing headlines, and stopped synthesis when there was no evidence. In controlled tests, we simulated a GDELT rate limit and a bad model draft. All five routes matched what we expected. This tells us how the tested paths behaved. It does not cover every possible situation.',s=>{
    measure(s,'5 / 5','Expected routes matched',X,2.48,4.2);
    kicker(s,'Real executions',5.09,1.76,3.32);
    kicker(s,'Controlled failures',9.13,1.76,3.52);
    rule(s,5.09,2.13,3.72); rule(s,9.13,2.13,3.52);
    ['Reused scores','Scored missing text','Handled empty evidence'].forEach((v,i)=>
      text(s,v,5.09,2.42+i*.78,3.80,.49,{fontSize:20}));
    ['Source rate limit','Invalid report draft'].forEach((v,i)=>
      text(s,v,9.13,2.42+i*.78,3.50,.49,{fontSize:20}));
    caption(s,'Five tested situations, including two controlled failures.',X,6.25);
  }]],'Did the tested runs follow their expected paths?', 'All five tested routes matched.',
  'A workflow can choose the right path and still receive a weak report draft. What did we see?', 'Phase 7 · real and controlled routing scenarios');

story('Can We Trust the Generated Reports?','The results',[[85,
  'We asked for five reports on the same frozen Microsoft evidence. Four repairs brought the total to nine drafts. All nine parsed as JSON and all seventy citation ID occurrences matched supplied evidence. Still, only one of five reports passed. The eight rejected drafts broke the rule that exact numbers belong in the verified figures. An AI-assisted human review checked fifteen entries from three headlines, including repeated claims. Ten had full support. Four had partial support. One had none. The sample is too small to compare accepted and rejected outputs reliably. The later NVIDIA repair passed in a separate run and does not change this result.',s=>{
    kicker(s,'Format and checks',X,1.67,5.74);
    kicker(s,'Support for claims',6.82,1.67,5.79);
    png(s,picture.validation,X,2.01,5.80,3.11);
    png(s,picture.grounding,6.82,2.01,5.80,3.11);
    text(s,'9 / 9 JSON drafts · 70 / 70 known IDs\n1 / 5 accepted reports',X,5.21,5.83,.85,{fontSize:19,bold:true});
    text(s,'10 supported · 4 partial · 1 unsupported\n15 claim entries reviewed',6.82,5.21,5.81,.85,{fontSize:19,bold:true});
    caption(s,'Correct format and valid citations do not guarantee factual support.',X,6.44);
  }]],'Does a valid draft always have supported claims?', 'Only one of five reports passed. Claim support is a separate check.',
  'When a result has already passed and still matches, can we save time?', 'Phase 7 Microsoft experiment and AI-assisted human review');

story('Why Reuse Previous Results?','The results',[[60,
  'If the same text and model still match, we can reuse its score. In three paired runs, median time fell from about 249 milliseconds to 24.4. Report reuse returned an already validated report for the same run and settings. One accepted new report took 17.83 seconds. Three cached requests had a median of 43.5 milliseconds and made no new chat calls. The 409 times figure describes only that comparison.',s=>{
    kicker(s,'FinBERT scores · three paired runs',X,1.72,5.87);
    kicker(s,'Qwen3 report · one new, three cached',6.82,1.72,5.80);
    text(s,'249.0 ms → 24.4 ms',X,2.08,5.81,.62,{fontSize:27,bold:true});
    text(s,'17.83 s → 43.5 ms',6.82,2.08,5.79,.62,{fontSize:27,bold:true});
    text(s,'10.2× faster in the test',X,2.84,5.79,.38,{fontSize:18,color:C.blueText});
    text(s,'≈409× faster in this comparison',6.82,2.84,5.79,.38,{fontSize:18,color:C.blueText});
    png(s,picture.cache,X,3.66,W,2.96);
  }]],'What changes when the same work can be reused?', 'Reuse avoids repeat inference on matching inputs.',
  'Let us see how the user sees those results in the application.', 'Phase 7 latency benchmark · separate scales in the chart');

story('From the Idea to the Application','The demonstration',[[45,
  'This is the actual dashboard. The overview shows the company, the period, and the number of headlines we analyzed. Market News lets us inspect dates and links. AI Agent shows what ran. Intelligence Reports shows saved findings and their citations. We will use Historical mode for the demo so the same evidence is available.',s=>{
    png(s,picture.opening,X,1.49,7.85,5.32);
    const list=['Overview and news evidence','AI Agent execution trace','Saved reports and citations','Live or Historical mode'];
    list.forEach((v,i)=>{
      const y=2.12+i*.91;
      rule(s,8.78,y-.12,3.84);
      text(s,v,8.78,y,3.83,.69,{fontSize:20,bold:i===0});
    });
  }]],'Where can a reader inspect the result?', 'The dashboard links sentiment, evidence, runs and reports.',
  'Let us run the historical example and check the trace.', 'Actual Phase 7.3 historical dashboard');

story('Can We See the Agent in Action?','The demonstration',[[195,
  'Before the defense, use the presentation README to start the API and dashboard with the saved historical database. Allow about forty seconds to choose NVIDIA, Historical, December 6, 2026 UTC and thirty days, then show the dated evidence and its source. Spend about one minute running AI Agent with a maximum of fifty and synthesis off. Show the trace: thirty-one reused scores, zero new scores and no live collection. Spend about one minute opening the existing validated report and showing an original source citation. The earlier NVIDIA report passed after one repair. If the application cannot open, use this trace screenshot and the overview on the previous slide. Keep the demo within three minutes and fifteen seconds.',s=>{
    kicker(s,'Demo setup',X,1.81,4.89);
    text(s,'NVIDIA · Historical',X,2.20,5.65,.69,{fontSize:29,bold:true});
    ['December 6, 2026 UTC · 30 days','Maximum 50 · cached only','31 eligible and scored','Open the saved report'].forEach((v,i)=>
      text(s,v,X,3.08+i*.61,5.47,.47,{fontSize:19}));
    png(s,picture.trace,6.26,1.63,6.35,5.12);
  }]],'Can we reproduce a cached historical run?', 'The demo reuses 31 NVIDIA predictions and opens the saved report.',
  'We have seen the agent choose what to do. How much autonomy does that really give it?', 'Actual cached NVIDIA trace · report d0d609da…');

story('Is MarketPulse AI truly autonomous, or is it an adaptive workflow?','The conclusion',[[130,
  'Our first question was whether an AI agent could turn financial news into useful and reliable sentiment analysis. This project shows how we can do part of that work with evidence we can inspect. The system checks what data it has, chooses a permitted step and knows when to stop. It can reuse work or respond to a failure. We still set the goal, the available actions and the decision rules. The workflow does not create new tools, invent arbitrary plans, or learn a new policy during a run. The formal term is bounded operational autonomy. The value of the project is how it brings sentiment, routing, evidence-based reports and repeatable analysis together.',s=>{
    kicker(s,'Conclusion',X,.42,11,C.cyan);
    text(s,'Is MarketPulse AI truly autonomous,\nor is it an adaptive workflow?',X,.88,11.92,1.56,
      {fontSize:38,bold:true,color:C.white});
    kicker(s,'What it can do',X,2.91,5.74,C.cyan);
    kicker(s,'What sets its limits',6.83,2.91,5.78,C.cyan);
    text(s,'Observe the state\nChoose a permitted action\nReuse, handle failures and stop',X,3.32,5.80,1.50,
      {fontSize:22,color:C.white});
    text(s,'The user sets the goal.\nThe developer sets the actions\nand the decision rules.',6.83,3.32,5.78,1.50,
      {fontSize:22,color:C.white});
    rule(s,X,5.26,W,C.darkLine);
    text(s,'An adaptive agentic workflow with limited autonomy.',X,5.53,W,.53,
      {fontSize:26,bold:true,color:C.white});
    text(s,'Academic term: bounded operational autonomy.',X,6.20,W,.33,{fontSize:17,color:C.light});
  }]],'How much can the workflow decide for itself?', 'It adapts within goals, actions and rules defined in advance.',
  'End on the autonomy answer. Use the appendix if asked for details.', 'Project conclusion · observed capabilities and limits',{dark:true,cover:true});

appendix('A','FinBERT Architecture and Inference','Pinned snapshot config · verified model report',
  'BERT uses an encoder and a three-class head. The project runs pretrained weights and does not tune training parameters.',s=>{
    table(s,['What comes from the model','Verified value'],[
      ['Weights','ProsusAI/finbert'],
      ['Pinned revision','0bc2ac10dda6929bcb1f77ccc43c7ec5c424f031'],
      ['Architecture','12 layers · 12 attention heads · hidden size 768'],
      ['Parameters and positions','109,484,547 parameters · up to 512 positions'],
      ['Application inference','CPU · batch 8 · truncate at 128 tokens · eval mode'],
      ['Output','Positive, negative, neutral · softmax probabilities'],
    ],X,1.78,[3.78,8.23],.65,17);
    caption(s,'The input cap is an application setting. The position limit belongs to the pretrained model.');
  });

appendix('B','Qwen3 Settings and Hardware','Ollama manifest · Phase 7 measured environment',
  'The model file size is not the same as memory use. FinBERT ran on CPU. The Ollama observation used about 2.34 GB of VRAM from a 3.53 GB resident allocation. Other sampling settings are unspecified by the application.',s=>{
    table(s,['Setting','Verified value'],[
      ['Model package','qwen3:4b-instruct · about 4B · GGUF Q4_K_M · 2.497 GB'],
      ['Digest','0edcdef34593eac1aa2be9c7d06c432dcf81945adca5eca2f27662c18f168ba0'],
      ['Request limits','Temperature 0.2 · context 4,096 · output 512'],
      ['Runtime','Ollama 0.40.21 · one default slot · one repair · think=false'],
      ['Laptop','Intel i5-11400H · 15.84 GiB RAM · RTX 3050 Ti Laptop'],
      ['Observed generation','19.15 tokens per second for the accepted Phase 7 report'],
    ],X,1.78,[3.28,8.73],.65,15);
    caption(s,'These are inference settings and measurements from one local machine.');
  });

appendix('C','Complete LangGraph Workflow','docs/agent-workflow.md · verified compiled figure 08b',
  'The compiled workflow has 14 nodes, including start and end, and 21 transitions. Historical mode keeps the same graph and forces cached-only.',s=>{
    png(s,picture.graph,X,1.51,2.83,5.23);
    table(s,['Node','Outgoing transitions'],[
      ['__start__','inspect_data, generate_synthesis'],
      ['inspect_data','aggregate, analyze_sentiment, collect'],
      ['collect / collect_follow_up','inspect_data from each'],
      ['analyze_sentiment / aggregate','aggregate / assess_evidence'],
      ['assess_evidence','collect_follow_up, prepare_evidence'],
      ['prepare_evidence / persist_evidence','__end__ or persist_evidence / generate_synthesis'],
      ['generate_synthesis / repair_synthesis','validate_synthesis, finalize_report from each'],
      ['validate_synthesis','repair_synthesis, finalize_report'],
      ['finalize_report','__end__'],
    ],3.75,1.61,[3.87,5.04],.48,13);
    caption(s,'14 nodes including start and end · 21 transitions',3.75,6.61,8.81);
  });

appendix('D','Classification Metrics and Errors','SEntFiN 1.0 · Phase 7 FinBERT metrics',
  'The normalized comparison with Financial PhraseBank found zero exact matches. It cannot rule out related text or other training exposure. SEntFiN includes entity-level labels. The model classifies the headline text.',s=>{
    table(s,['Metric','What it measures','Result'],[
      ['Accuracy','Correct / total','153 / 200 = 76.5%'],
      ['Macro precision','Average of TP / (TP + FP) across classes','0.7794'],
      ['Macro recall','Average of TP / (TP + FN) across classes','0.7696'],
      ['Macro F1','Average of 2PR / (P + R) across classes','0.7687'],
      ['Reference mix','Negative / neutral / positive','60 / 68 / 72'],
      ['Score / confidence','P(positive) − P(negative) / max probability','Per document'],
    ],X,1.81,[2.42,6.01,3.58],.62,16);
    caption(s,'The most common error was positive → neutral, with 22 cases.');
  });

appendix('E','Report Validation and Claim Support','Phase 7 synthesis metrics and completed annotation worksheet',
  'The claim review was AI-assisted human review. It included repeated claims and three unique headlines. Numerical placeholders limited verification. The unequal sample does not support a reliable comparison between accepted and rejected outputs.',s=>{
    table(s,['Judgment','Accepted report','Rejected drafts','All'],[
      ['Supported','2 / 3','8 / 12','10 / 15'],
      ['Partially supported','1 / 3','3 / 12','4 / 15'],
      ['Unsupported','0 / 3','1 / 12','1 / 15'],
      ['Contradicted / not assessable','0 / 3','0 / 12','0 / 15'],
    ],X,1.79,[4.35,2.66,2.66,2.34],.59,17);
    pair(s,'Why drafts failed','All eight rejected drafts triggered the rule on numbers in the prose.',X,5.02,6.0);
    pair(s,'What 14/15 means','At least some support. It is not factual accuracy.',6.82,5.02,5.68);
  });

appendix('F','Historical Dates and Cache Rules','Phase 7.3 import and cached execution',
  'Historical and live results use separate evidence scopes. Only NVDA crossed the coverage threshold. Importing the snapshot again inserted zero rows.',s=>{
    table(s,['What we check','How it works'],[
      ['Historical dates','Only imported evidence published within the selected inclusive UTC dates.'],
      ['Collection','Historical mode forces cached-only. It cannot call GDELT or EDGAR.'],
      ['Company coverage','NVDA 31 · AAPL 9 · TSLA 5 · AMZN 3 · MSFT 2'],
      ['Prediction reuse','Same article, text hash, model, revision and token cap.'],
      ['Report reuse','Same saved run, evidence, prompt, language, model digest and settings.'],
    ],X,1.81,[3.26,8.75],.68,16);
    caption(s,'Nov 7–Dec 6, 2026 UTC · Webz.io snapshot · 50 eligible and scored records.');
  });

appendix('G','Data Sources We Considered','Phase 7.1, 7.2 and 7.3 recorded feasibility checks',
  'The RSS comparison used 18 archived GDELT observations across the tracked companies. No stored GDELT item qualified within the same window. The RSS outlets were not tested as a long-term replacement.',s=>{
    table(s,['Source','What we found','Decision'],[
      ['GDELT','Live coverage varied and HTTP 429 could stop collection.','Keep as a live source.'],
      ['SEC EDGAR','Official filings supplied context in metadata.','Keep context-only.'],
      ['Twitter / X','Permitted access was not established. No live collection was attempted.','Do not integrate.'],
      ['RSS','Two eligible NVIDIA releases in one 14-day measurement.','Insufficient as a replacement.'],
      ['Webz.io snapshot','Four pinned archives, 50 dated eligible headlines.','Use a fixed historical import.'],
    ],X,1.79,[2.55,5.70,3.76],.70,16);
  });

appendix('H','References and Reproduction','Primary sources · project evaluation and historical verification',
  'The project documentation records the sources, build commands, experimental measures and their limits.',s=>{
    const repo='https://github.com/AshVenn/MarketPulse-AI';
    const refs=[
      ['Devlin et al. · BERT','https://arxiv.org/abs/1810.04805'],
      ['Araci · FinBERT','https://arxiv.org/abs/1908.10063'],
      ['ProsusAI/finbert','https://huggingface.co/ProsusAI/finbert'],
      ['Sinha et al. · SEntFiN 1.0','https://arxiv.org/abs/2305.12257'],
      ['Qwen3 Technical Report','https://arxiv.org/abs/2505.09388'],
      ['LangGraph documentation','https://docs.langchain.com/oss/python/langgraph/overview'],
      ['Ollama Chat API','https://docs.ollama.com/api/chat'],
      ['GDELT DOC API','https://blog.gdeltproject.org/gdelt-doc-2-0-api-debuts/'],
      ['SEC EDGAR API','https://www.sec.gov/search-filings/edgar-application-programming-interfaces'],
      ['Webz.io historical dataset','https://github.com/Webhose/financial-news-dataset'],
      ['Phase 7 results',repo+'/blob/main/evaluation/RESULTS.md'],
      ['Historical demonstration',repo+'/blob/main/docs/rapport/PHASE_7_3_HISTORICAL_ANALYSIS.md'],
    ];
    refs.forEach(([value,url],i)=>{
      const x=i<6?X:6.85,y=1.86+(i%6)*.62;
      text(s,value,x,y,5.74,.45,{fontSize:19,color:C.blueText,hyperlink:{url}});
      rule(s,x,y+.47,5.70);
    });
  });

function writeOutline() {
  const lines=main.map(m=>[
    '## '+m.logical+'. '+m.title,
    '',
    '**Time:** '+clock(m.seconds)+' · **Physical slides:** '+m.physical,
    '',
    '**Question:** '+m.question,
    '',
    '**Takeaway:** '+m.takeaway,
    '',
    '**Transition:** '+m.next,
  ].join('\n')).join('\n\n');
  const header=['# MarketPulse AI storytelling outline','',research,'',
    'The main talk lasts 30 minutes, including 4 minutes for the interface and demo.',
    'There are 24 topics across 30 physical main slides. Press Next to advance the builds on topics 10, 14, 16 and 17.',
    'Eight appendix slides follow the conclusion and are outside the planned time.',''].join('\n');
  fs.writeFileSync(path.join(__dirname,'presentation_storytelling_outline.md'),header+'\n'+lines+'\n','utf8');
}

async function generate() {
  const mainCount=main.reduce((sum,item)=>sum+item.physical,0);
  if(main.length!==24 || mainCount!==30 || pages.length!==38 ||
    main.reduce((sum,item)=>sum+item.seconds,0)!==1800 ||
    main.slice(21,23).reduce((sum,item)=>sum+item.seconds,0)!==240) {
    throw new Error('Expected 24 topics across 30 main pages in 30 minutes, plus 8 backup slides.');
  }
  const zip=await JSZip.loadAsync(await deck.write({outputType:'nodebuffer'}));
  const typesName='[Content_Types].xml';
  const types=await zip.file(typesName).async('string');
  // PptxGenJS 4.0.1 lists one master override per slide, but writes just one master.
  zip.file(typesName,types.replace(/<Override PartName="\/(ppt\/slideMasters\/slideMaster\d+\.xml)"[^>]*\/>/g,
    (override,part)=>zip.file(part)?override:''));
  for(const [index,page] of pages.entries()) {
    if(!page.fade) continue;
    const name='ppt/slides/slide'+(index+1)+'.xml';
    const xml=await zip.file(name).async('string');
    const endColorMap='</p:clrMapOvr>';
    if(!xml.includes(endColorMap) || xml.includes('<p:transition')) throw new Error('Unexpected slide XML '+name);
    // Keep each build advance click-controlled and use only the standard slide fade.
    zip.file(name,xml.replace(endColorMap,endColorMap+'<p:transition spd="fast" advClick="1"><p:fade/></p:transition>'));
  }
  const output=await zip.generateAsync({type:'nodebuffer',compression:'DEFLATE'});
  fs.writeFileSync(path.join(__dirname,'MarketPulse_AI_Presentation_V2_Storytelling.pptx'),output);
  writeOutline();
}
generate().catch(error=>{console.error(error);process.exitCode=1;});
