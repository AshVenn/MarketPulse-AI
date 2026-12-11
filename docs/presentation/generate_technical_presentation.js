const fs = require('node:fs');
const path = require('node:path');
const {createRequire} = require('node:module');
const root = path.resolve(__dirname, '../..');
const build = path.join(root, 'data/phase8-1-presentation');
const pptxModule = require.resolve(path.join(build, 'node_modules/pptxgenjs'));
const PptxGenJS = require(pptxModule);
const JSZip = createRequire(pptxModule)('jszip');
const deck = new PptxGenJS();
deck.layout = 'LAYOUT_WIDE';
deck.title = 'MarketPulse AI';
deck.subject = 'Academic defense · financial sentiment and agentic orchestration';
deck.author = 'Zouhairi Youness';
deck.lang = 'en-US';

const W = 13.3333, X = 0.65;
const C = {
  navy: '061325', blue: '146AF2', cyan: '00C5EE', ink: '14243C',
  paper: 'F6F8FC', white: 'FFFFFF', slate: '455770', light: 'ACC2DD',
  rule: 'D5DFEC', pale: 'E8F1FF', green: '087550', red: 'A82D44',
  gray: '55657A', darkLine: '2A405B', darkBlue: '17355A',
};
const font = 'Arial';
const captures = 'docs/rapport/captures';
const figures = 'data/phase7-evaluation/figures';
const entries = [];
const S = deck.ShapeType;
const sectionFor = n => n < 5 ? 'Research problem' : n < 13 ? 'Technical design'
  : n < 16 ? 'Engineering constraints' : n < 20 ? 'Evaluation' : n < 22 ? 'Demonstration' : 'Conclusion';
const links = {
  bert: 'https://arxiv.org/abs/1810.04805', fin: 'https://arxiv.org/abs/1908.10063',
  hf: 'https://huggingface.co/ProsusAI/finbert', sent: 'https://arxiv.org/abs/2305.12257',
  graph: 'https://docs.langchain.com/oss/python/langgraph/overview', qwen: 'https://arxiv.org/abs/2505.09388',
  ollama: 'https://docs.ollama.com/api/chat', gdelt: 'https://blog.gdeltproject.org/gdelt-doc-2-0-api-debuts/',
  sec: 'https://www.sec.gov/search-filings/edgar-application-programming-interfaces',
  webz: 'https://github.com/Webhose/financial-news-dataset/tree/12bc98283df6fd5edc9751e079ebdec2121b4cf7',
  terms: 'https://github.com/Webhose/free-news-datasets/blob/master/tou.MD',
  repo: 'https://github.com/AshVenn/MarketPulse-AI',
};
const question = 'How can an AI-driven agent transform heterogeneous, limited and potentially unreliable financial information into structured, evidence-grounded market sentiment intelligence?';
const noteReferences = {
  2:[links.gdelt,links.sec], 5:[links.gdelt,links.sec], 7:[links.bert,links.fin,links.hf],
  8:[links.hf], 10:[links.graph], 11:[links.qwen,links.ollama], 14:[links.webz,links.terms],
  16:[links.sent,links.hf], 23:[links.hf], 24:[links.ollama,links.qwen], 25:[links.graph],
};

function text(s, value, x, y, w, h, o = {}) {
  s.addText(value, {x, y, w, h, margin: 0, fontFace: font, fontSize: 20, color: C.ink,
    valign: 'middle', ...o});
}
function rect(s, x, y, w, h, fill, border = fill) {
  s.addShape(S.rect, {x, y, w, h, fill: {color: fill}, line: {color: border, width: 0.65}});
}
function rule(s, x, y, w, color = C.rule) {
  s.addShape(S.line, {x, y, w, h: 0, line: {color, width: 0.9}});
}
function arrow(s, x1, y1, x2, y2, color = C.blue) {
  const reversed = x1 > x2 || (x1 === x2 && y1 > y2);
  s.addShape(S.line, {x: Math.min(x1,x2), y: Math.min(y1,y2), w: Math.abs(x2-x1), h: Math.abs(y2-y1),
    flipV: (x2-x1)*(y2-y1) < 0, line: {color, width: 1.55,
      [reversed ? 'beginArrowType' : 'endArrowType']: 'triangle'}});
}
function node(s, label, x, y, w, h, tone = C.pale) {
  rect(s, x, y, w, h, tone);
  text(s, label, x+0.08, y+0.04, w-0.16, h-0.08, {fontSize: 17, bold: true, align: 'center',
    color: tone === C.darkBlue || tone === C.blue ? C.white : C.ink});
}
function flow(s, labels, x, y, w, h = 0.75) {
  const gap = 0.26;
  const width = (w - gap*(labels.length-1))/labels.length;
  labels.forEach((label, i) => {
    const left = x+i*(width+gap);
    node(s,label,left,y,width,h,i===labels.length-1 ? C.darkBlue : C.pale);
    if (i) arrow(s,left-gap+0.025,y+h/2,left-0.025,y+h/2);
  });
}
function image(s, relative, x, y, w, h) {
  const filename = path.join(root, relative);
  if (!fs.existsSync(filename)) throw new Error('Missing presentation asset '+relative);
  const png = fs.readFileSync(filename);
  const aspect = png.readUInt32BE(16) / png.readUInt32BE(20);
  const width = Math.min(w,h*aspect);
  const height = width/aspect;
  s.addImage({path:filename, x:x+(w-width)/2, y:y+(h-height)/2, w:width, h:height,
    altText:path.basename(filename)});
}
function label(s, value, x, y, w, color = C.blue) {
  text(s, value.toUpperCase(), x, y, w, .25, {fontSize: 12, bold: true, color, charSpacing: 1});
}
function items(s, list, x, y, w, gap = .67, size = 20, dark = false) {
  list.forEach((value,i) => {
    rect(s,x,y+.17+i*gap,.07,.13,dark ? C.cyan : C.blue);
    text(s,value,x+.23,y+i*gap,w-.23,gap-.07,{fontSize:size,color:dark ? C.white : C.ink});
  });
}
function noteLine(s, value, color = C.slate) {
  text(s,value,X,6.48,12.0,.38,{fontSize:14,color});
}
function panelTitle(s, title, x, y, w, color = C.ink) {
  text(s,title,x,y,w,.42,{fontSize:23,bold:true,color});
}
function stat(s, value, caption, x, y, w, color = C.blue) {
  text(s,value,x,y,w,.72,{fontSize:40,bold:true,color});
  text(s,caption,x,y+.79,w,.43,{fontSize:16,color:C.slate});
}
function table(s, headers, rows, x, y, widths, rowH = .53, size = 16) {
  s.addTable([headers.map(value=>({text:value,options:{color:C.white,fill:C.darkBlue,bold:true}})), ...rows],
    {x,y,w:widths.reduce((sum,width)=>sum+width,0),h:rowH*(rows.length+1),colW:widths,rowH,
      fontFace:font,fontSize:size,color:C.ink,border:{color:C.rule,pt:.65},
      fill:C.white,margin:[.07,.12,.07,.12],valign:'middle',autoPage:false});
}
function bars(s, rows, x, y, w, maximum, step = .55, labelWidth = 1.5) {
  for (const [i,[name,value,color,formatted]] of rows.entries()) {
    const yy=y+i*step;
    const track=w-labelWidth-.99;
    text(s,name,x,yy,labelWidth-.1,.32,{fontSize:16,bold:true});
    rect(s,x+labelWidth,yy+.065,track,.20,C.rule);
    if (value>0) rect(s,x+labelWidth,yy+.065,track*value/maximum,.20,color);
    text(s,formatted ?? String(value),x+w-.92,yy,.92,.32,{fontSize:15,bold:true,align:'right'});
  }
}
function add(title, seconds, ask, takeaway, transition, notes, source, draw, opts = {}) {
  const i = entries.length+1;
  const appendix = i>22;
  const number = appendix ? String.fromCharCode(64+i-22) : String(i).padStart(2,'0');
  const dark = opts.dark;
  const s = deck.addSlide();
  s.background = {color:dark ? C.navy : C.paper};
  if (!opts.cover) {
    label(s,appendix ? 'Technical appendix '+number : sectionFor(i),X,.43,10,dark ? C.cyan : C.blue);
    text(s,title,X,.80,12.01,.72,{fontSize:title.length>52 ? 32 : 36,bold:true,color:dark ? C.white : C.ink});
  }
  draw(s);
  rule(s,X,7.025,W-2*X,dark ? C.darkLine : C.rule);
  text(s,source,X,7.10,11.1,.22,{fontSize:10,color:dark ? C.light : C.slate});
  text(s,number,12.00,7.075,.65,.28,{fontSize:13,bold:true,color:dark ? C.cyan : C.blue,align:'right'});
  s.addNotes([`Estimated speaking time ${duration(seconds)}${appendix ? ' (technical backup, outside the 30-minute plan)' : ''}.`,
    notes, 'Transition. '+transition, 'Source. '+source, ...(noteReferences[i] ?? [])]);
  entries.push({i,number,title,seconds,ask,takeaway,transition});
}
function duration(seconds) {
  return `${Math.floor(seconds/60)}:${String(seconds%60).padStart(2,'0')}`;
}

add('MarketPulse AI',30,'What research problem motivates the project?',
  'The project studies how evidence quality and workflow decisions affect financial sentiment intelligence.',
  'Begin with the sources of uncertainty in everyday financial coverage.',
  'My project asks how we can turn financial coverage into an analysis a reader can inspect and reproduce. I will show why headline classification is only one step, how the workflow decides what to do with incomplete evidence, and what the experiments establish. The demonstration uses a fixed historical NVIDIA sample so the evidence and execution can be verified.',
  'Academic presentation · Faculty of Sciences Ben M\'Sik',s=>{
    image(s,'frontend/public/brand/icon-299.png',10.07,1.05,2.12,2.12);
    label(s,'Master’s project defense',X,.80,8,C.cyan);
    text(s,'MarketPulse AI',X,1.32,9.0,1.14,{fontSize:62,bold:true,color:C.white});
    text(s,'From Financial Information to Agentic\nMarket Sentiment Intelligence',X,2.66,9.1,1.23,
      {fontSize:30,color:C.light});
    rule(s,X,4.36,11.9,C.darkLine);
    text(s,'Zouhairi Youness',X,4.71,5.5,.39,{fontSize:25,bold:true,color:C.white});
    text(s,'Professor Chemlal Yman',X,5.23,5.7,.32,{fontSize:20,color:C.light});
    text(s,"Master of Excellence in Artificial Intelligence\nFaculty of Sciences Ben M'Sik\n2026–2027",
      6.25,4.72,6.1,1.36,{fontSize:19,color:C.white});
  },{dark:true,cover:true});

add('Why is financial information difficult to interpret?',65,'Why is raw financial coverage hard to use?',
  'Articles and filings arrive with different formats, dates and coverage.',
  'Define what we want to infer from a usable headline.',
  'A news discovery index can return a title, a link and an observation time. A regulator publishes records with a different purpose and format. A publisher can repeat a syndicated story. Those items may look similar in a list while having different evidentiary value. Even after monitoring becomes automated, we must determine company relevance, the date and whether we have enough meaningful text. We therefore store provenance before asking a model to interpret anything.',
  'Project architecture · GDELT DOC API · SEC EDGAR',s=>{
    const labels=['News discovery','Official disclosures','Published archives'];
    labels.forEach((v,i)=>{node(s,v,X,2+i*.9,3.0,.59);arrow(s,3.69,2.295+i*.9,4.21,2.295+i*.9);});
    rect(s,4.25,1.94,3.4,2.53,C.darkBlue);
    text(s,'Fragmented\nfinancial information',4.57,2.61,2.8,1.12,{fontSize:25,bold:true,color:C.white});
    items(s,['Inconsistent dates','Uneven company coverage','Duplicate or inaccessible items'],8.15,2.00,4.46,.82,19);
    noteLine(s,'An analyzable record needs a traceable source, relevant text and a defensible time window.');
  });

add('What does financial sentiment measure?',60,'What do positive, negative and neutral mean?',
  'The label describes the tone expressed toward a company in selected evidence.',
  'Move from classifying individual headlines to designing a complete evidence workflow.',
  'These three illustrative headlines express favorable, unfavorable or descriptive information. The category concerns the language in the headline. Investors can price positive news differently, and a strong operating result does not necessarily produce a positive market reaction. Financial sentiment therefore differs from overall investor sentiment, company performance, a price forecast and a trading signal. Also, the same article can express different tones toward several entities. The application screens for company relevance, while FinBERT classifies the supplied text.',
  'Illustrative headlines · FinBERT label mapping',s=>{
    [['Positive','Company raises its revenue outlook',C.green],['Negative','Company cuts guidance after weak demand',C.red],
      ['Neutral','Company schedules its quarterly results call',C.gray]].forEach(([heading,line,color],i)=>{
      const y=1.93+i*1.13;
      rule(s,X,y,12.0);
      text(s,heading,X,y+.13,2.25,.63,{fontSize:22,bold:true,color});
      text(s,line,3.0,y+.13,9.6,.63,{fontSize:23});
    });
    noteLine(s,'Illustrative examples. The unit of analysis is a selected financial headline.');
  });

add('From financial data to financial intelligence',85,'What is the central research question?',
  'Reliable interpretation depends on evidence screening and state-dependent decisions.',
  'Identify what each source can contribute to those decisions.',
  'The research question brings together three issues. First, what evidence is available and fit for the requested company and time window? Second, what do the selected texts express? Third, what can a reader reasonably conclude from the evidence we actually have? A classifier addresses the second issue. The application must also preserve provenance, recognize gaps, decide when to collect or reuse results and turn verified aggregates into readable evidence-based prose. These parts answer different questions and are evaluated independently.',
  'MarketPulse AI research question',s=>{
    text(s,question,X,1.70,11.55,2.18,{fontSize:32,bold:true});
    flow(s,['Raw information','Evidence','Interpretation','Decisions','Intelligence'],X,4.26,12.0,.85);
    noteLine(s,'A classifier supplies a label. Evidence handling and orchestration determine what that label can support.');
  });

add('Selecting financial information sources',65,'Why use both GDELT and SEC EDGAR?',
  'GDELT supplies discoverable headlines. SEC EDGAR supplies official filing context.',
  'Follow both inputs through the evidence quality checks.',
  'GDELT provides global discovery and article metadata. The collector queries company-specific search terms and preserves the article URL and publisher. Source observations can lack a true publication timestamp, so the data model distinguishes publication and observation. SEC submissions supply official filing types, dates, identifiers and links. MarketPulse AI uses that metadata to contextualize company activity. The implementation excludes these records from headline sentiment scoring, since identifiers and filing labels carry little substantive sentiment text. Google News and Yahoo remain disabled under their access constraints.',
  'GDELT DOC 2.0 · SEC Data APIs · collectors/gdelt.py and sec_edgar.py',s=>{
    panelTitle(s,'GDELT',X,1.87,5.6,C.blue);
    panelTitle(s,'SEC EDGAR',6.85,1.87,5.6,C.blue);
    rule(s,X,2.40,5.6); rule(s,6.85,2.40,5.6);
    items(s,['Global headline discovery','Article titles, links and source metadata','Eligible financial text can be scored'],X,2.61,5.58,.82,20);
    items(s,['Official filing and disclosure records','Form, filing date and original link','Filing metadata provides context only'],6.85,2.61,5.62,.82,20);
    noteLine(s,'The project collects metadata and headlines. Each adapter retains its own provenance and failure status.');
  });

add('Can every collected document be analyzed?',80,'How does the application build comparable evidence?',
  'The pipeline screens relevance, time, duplication and text eligibility before scoring.',
  'Choose a classifier for the evidence that survives screening.',
  'Normalization cleans HTML, whitespace and known tracking parameters. Company matching checks names and ticker aliases. Ambiguous aliases and product mentions require additional context. Live retrieval can use an observation or collection date when publication is unavailable, and that gap stays visible. Historical queries compare original publication dates only. The repository matches canonical URLs within a ticker and can merge exact normalized titles under date and publisher constraints. It retains source observations. Ten scored items is a presentation threshold for evidence coverage. It has no statistical power justification.',
  'services/collection.py · services/preprocessing.py · news_repository.py',s=>{
    flow(s,['Collect','Normalize','Company\nrelevance','Temporal\nfilter','Merge\nduplicates',
      'Sentiment\neligibility','SQLite'],X,2.05,12.0,.91);
    items(s,['Company aliases need context when ambiguous.','Known publication dates stay separate from observation dates.',
      'Ten scored eligible items trigger the indicative coverage target.'],X,3.63,12.0,.67,19);
  });

add('Why FinBERT?',70,'Which classifier fits this local financial NLP task?',
  'A pretrained financial encoder supplies three-class probabilities with local CPU inference.',
  'Trace the transformation from tokens to the score seen by the dashboard.',
  'BERT is an encoder that uses bidirectional context to represent input tokens. Financial language benefits from contextual interpretation because the effect of words such as cut depends on what is cut. ProsusAI/finbert supplies existing financial-domain weights and a sentiment classification head fine-tuned before this project. A lexicon is simple and transparent but sensitive to wording. A general BERT encoder would require an appropriate task head. Generative classification is flexible but needs output handling and can cost more to run. These are design considerations. Our evaluation tested the chosen model against labeled data and a majority baseline, without benchmarking all those alternatives.',
  'Devlin et al. · Araci · ProsusAI/finbert model card',s=>{
    table(s,['Candidate','Design consideration'],[
      ['Lexicon','Fast and readable. Limited contextual interpretation.'],
      ['General BERT','Contextual encoder. Needs a suitable sentiment head.'],
      ['FinBERT','Financial-domain encoder with a three-class head and probabilities.'],
      ['Generative LLM','Flexible output. Greater local inference and validation burden.'],
    ],X,1.84,[3.15,8.85],.65,18);
    noteLine(s,'Design rationale. The project reused pretrained weights and performed inference only.');
  });

add('Inside financial sentiment classification',90,'How does one actual prediction become a label and score?',
  'The label, signed polarity score and confidence capture different properties.',
  'Ask what the application should do when a prediction is already available.',
  'The tokenizer creates IDs and attention masks. Padding aligns a batch and the mask suppresses padding positions. The classifier returns three logits. Softmax produces a normalized distribution and the maximum selects the label and confidence. In the saved NVIDIA example from the Phase 7.3 run, the neutral probability is largest. Subtracting the negative probability from the positive one gives a small positive score even though the label is neutral. Displayed probabilities are rounded after calculations. The application uses batching, batch padding and a 128-token truncation cap on CPU. model.eval() disables training behavior such as dropout. torch.inference_mode() avoids gradient bookkeeping.',
  'services/finbert.py · Phase 7.3 demonstration prediction fe784728…',s=>{
    flow(s,['Financial text','Tokenizer','BERT encoder','Classification head','Logits','Softmax'],X,1.75,12.0,.62);
    text(s,'pᵢ = exp(zᵢ) / Σⱼ exp(zⱼ)',X,2.62,6.2,.52,{fontSize:24,bold:true});
    label(s,'Saved NVIDIA example',X,3.26,5);
    bars(s,[['Positive',.192318,C.green,'0.192318'],['Negative',.053411,C.red,'0.053411'],
      ['Neutral',.754271,C.gray,'0.754271']],X,3.67,5.72,1,.58,1.25);
    items(s,['Class = argmax(p) = neutral','Score = P(positive) − P(negative) = +0.138907',
      'Confidence = max(p) = 0.754271'],6.57,3.47,5.98,.72,18);
    noteLine(s,'Inference configuration   CPU   /   batch size 8   /   128 tokens with truncation   /   evaluation mode');
  });

add('Why is a fixed pipeline insufficient?',60,'Which operations can depend on observed evidence?',
  'A state-dependent workflow can avoid redundant collection, scoring and generation.',
  'Show how LangGraph represents those decisions.',
  'A fixed sequence would collect, score and generate regardless of what already exists. On a cached rerun, a previous prediction may still be valid. In a rate-limited run, collecting again can be counterproductive. When evidence is empty, synthesis should stop. This motivates explicit checks and branches. We did not run a full competing fixed-pipeline system. Our evidence for adaptation comes from the observed routes and the separately measured reuse timings.',
  'agents/state.py · agents/workflow.py',s=>{
    label(s,'Conceptual fixed pipeline',X,1.80,8);
    flow(s,['Collect','Score','Generate'],X,2.19,12.0,.74);
    label(s,'Questions that govern the adaptive route',X,3.34,10);
    items(s,['What is already stored, and which predictions still match?','Is collection permitted for this request and source state?',
      'Is the evidence sufficient, and did the user request synthesis?'],X,3.75,12.0,.65,21);
    noteLine(s,'Examples describe the design. The evaluation used predefined routing scenarios.');
  });

add('LangGraph decisions and actions',95,'How does state determine the route?',
  'Deterministic Python conditions select among predefined branches and bound retries.',
  'Explain how the optional synthesis step uses Qwen3.',
  'The state carries request options, evidence counts, attempted operations, source failures and synthesis work. A node performs a step and returns updates. An edge connects steps, and a conditional edge selects a transition from state. Cached-only, the default, reuses stored evidence and can score missing items locally. Automatic mode can collect once and take one eligible GDELT follow-up following a healthy first round. Throttling blocks follow-up for the affected source, while other evidence stays usable. After preparing evidence, a run can finish or persist its snapshot before optional synthesis. A saved run can also enter synthesis directly. Python implements the predicates. Qwen3 never plans or selects arbitrary tools.',
  'Simplified workflow · agents/workflow.py · full graph in Appendix C',s=>{
    flow(s,['Inspect evidence','Reuse or score','Aggregate','Assess','Prepare evidence'],X,2.55,12.0,.76);
    node(s,'Collect when allowed',X,1.69,3.1,.51);
    arrow(s,2.07,2.51,2.07,2.23);
    node(s,'One eligible GDELT follow-up',7.87,1.69,3.7,.51);
    arrow(s,9.73,2.51,9.73,2.23);
    flow(s,['Persist evidence','Optional synthesis','Validate or repair','Finalize'],X,4.08,12.0,.71);
    noteLine(s,'Cached-only is the default. Automatic collection and repair have explicit limits.');
  });

add('Why Qwen3 and Ollama?',75,'Why add local generation after classification?',
  'Qwen3 writes an interpretation from supplied evidence. Ollama provides local execution.',
  'Bring the source, data, AI and application layers into one architecture.',
  'FinBERT supplies per-document labels and signed scores. Qwen3 turns the saved evidence into a structured interpretation that readers can follow. Ollama serves the installed 4.0B qwen3:4b-instruct model on loopback. Its GGUF Q4_K_M package occupies 2.497 GB on disk. Smaller weights helped fit the available laptop while keeping paid inference costs at zero. Temperature controls sampling variability, context bounds input and generated tokens together, and the output cap constrains generation. One repair bounds repeated work. These are application choices. Other sampling settings are unspecified by the application, and neither model was trained or tuned for this project.',
  'backend/app/config.py · services/ollama.py · evaluation/RESULTS.md',s=>{
    panelTitle(s,'qwen3:4b-instruct',X,1.86,7.3);
    text(s,'4.0B parameters    /    GGUF Q4_K_M    /    2.50 GB on disk',X,2.41,12,.53,{fontSize:23,color:C.slate});
    [['0.2','Temperature'],['4,096','Context tokens'],['512','Maximum output tokens'],
      ['1','Repair attempt']].forEach(([value,caption],i)=>stat(s,value,caption,X+i*3.02,3.52,2.9));
    noteLine(s,'Ollama serves the local model over loopback. Requests use structured JSON and think=false.');
  });

add('Complete system architecture',65,'How do ingestion, inference and the dashboard connect?',
  'A single orchestrator coordinates local services over traceable stored evidence.',
  'Describe the sourcing constraints that shaped the final design.',
  'The left side shows two ways to obtain financial evidence. Live adapters or the historical import supply records with provenance. Normalization and filtering feed SQLite. FastAPI exposes these operations and reads stored evidence for the Next.js dashboard. A single LangGraph workflow inspects the store, runs FinBERT only for eligible missing predictions and persists the result. Optional synthesis uses Ollama and passes the draft through application validation. The dashboard receives data, trace and report from the API. SQLite links artifacts and preserves exact periods, which matters for reproducibility.',
  'docs/ARCHITECTURE.md · Phase 7.3 historical analysis',s=>{
    label(s,'Evidence ingestion',X,1.72,4);
    flow(s,['Live GDELT + EDGAR\nor historical dataset','Normalize and filter','SQLite evidence'],X,2.08,12.0,.85);
    label(s,'AI services',X,3.20,4);
    node(s,'FinBERT scoring',X,3.56,3.78,.85);
    node(s,'LangGraph orchestration',4.77,3.56,3.78,.85,C.darkBlue);
    node(s,'Optional Qwen3 synthesis\nvia Ollama',8.87,3.56,3.78,.85);
    arrow(s,4.73,3.98,4.46,3.98); arrow(s,8.58,3.98,8.83,3.98);
    s.addShape(S.line,{x:10.74,y:2.94,w:0,h:.23,line:{color:C.blue,width:1.55}});
    rule(s,6.66,3.17,4.08,C.blue);
    arrow(s,6.66,3.17,6.66,3.52);
    label(s,'Application layer',X,4.68,4);
    node(s,'Next.js dashboard',X,5.07,3.78,.72);
    node(s,'FastAPI',4.77,5.07,3.78,.72);
    node(s,'Run trace and saved reports',8.87,5.07,3.78,.72,C.darkBlue);
    arrow(s,6.66,5.03,6.66,4.45);
    arrow(s,4.46,5.43,4.73,5.43); arrow(s,8.58,5.43,8.83,5.43);
    noteLine(s,'FastAPI invokes the workflow and reads stored evidence, predictions and report snapshots.');
  });

add('When financial evidence is unavailable',95,'What did the system do when live coverage fell short?',
  'Access restrictions and sparse results led to a fixed historical alternative.',
  'Show exactly what the historical snapshot contributes.',
  'Live collection ran into HTTP 429 responses and missing publication times. EDGAR remains useful context and cannot fill a headline scoring gap. The Microsoft evaluation snapshot had five scored headlines with unknown publication dates. Twitter/X was evaluated for feasibility, but authorized access under the project constraints was unavailable and no live collection was attempted. In the bounded 14-day RSS study, two eligible NVIDIA releases survived and the other companies had zero in the measured combination with the stored GDELT evidence. The public archive was then selected for reproducibility. The zero-cost constraint and laptop resources limited which sources and models could be used.',
  'Phase 7.1 Twitter/X access decision · Phase 7.2 RSS measurements · Phase 7.3 snapshot',s=>{
    table(s,['Constraint','Attempt','Observed outcome'],[
      ['Rate limits and sparse headlines','Paced live collection','Partial coverage persisted across windows'],
      ['Authorized low-cost access','Twitter/X feasibility','No permitted live collection under project constraints'],
      ['More dated releases','Bounded RSS check','Two eligible NVDA items in the measured 14-day window'],
      ['Reproducibility','Pinned historical archives','Fixed publication window and traceable import'],
    ],X,1.81,[3.6,3.5,4.9],.70,17);
    noteLine(s,'The source studies establish practical coverage limits under the measured conditions.');
  });

add('Historical analysis as a reproducible alternative',100,'What changes when the window and evidence are frozen?',
  'Only NVIDIA met the ten-document threshold in the selected historical window.',
  'Forward the frozen evidence through the same synthesis safeguards.',
  'Live mode uses a moving window and may collect if the user permits it. Historical mode reads only imported records published in the fixed UTC window, including the reference date, and forces cached-only. The four pinned Webz.io archives totaled 9,870,559 bytes. Preparation selected 50 dated headlines with publisher and original URL. The first import inserted all 50 and the second inserted zero. All 31 NVIDIA headlines were eligible and scored. The other company totals fell short. The eligibility and coverage checks apply before interpretation. Historical evidence describes the selected archive period. Headline sampling and possible model exposure to later events limit any backtesting interpretation.',
  'Phase 7.3 report and demonstration JSON · Webz.io academic research terms',s=>{
    label(s,'Webz.io historical snapshot',X,1.77,5.9);
    panelTitle(s,'November 7–December 6, 2026 UTC',X,2.16,6.1);
    items(s,['Four pinned archives totaling 9.87 MB','50 dated headlines with publisher and source URL',
      'Second import inserted zero records','Zero external collection requests in verification'],X,2.79,6.05,.63,17);
    label(s,'Eligible and scored per company',6.87,1.77,5.7);
    s.addChart(deck.ChartType.bar,[{name:'Eligible and scored headlines',labels:['NVDA','AAPL','TSLA','AMZN','MSFT'],
      values:[31,9,5,3,2]}],{x:6.83,y:2.15,w:5.78,h:3.34,barDir:'bar',catAxisOrientation:'maxMin',
      chartColors:[C.blue],catAxisLabelColor:C.ink,catAxisLabelFontFace:font,catAxisLabelFontSize:14,
      valAxisMinVal:0,valAxisMaxVal:35,valAxisMajorUnit:10,valAxisLabelFontSize:11,
      valAxisLabelColor:C.slate,valGridLine:{color:C.rule,size:0.6},showValue:true,
      dataLabelPosition:'outEnd',dataLabelFormatCode:'0',dataLabelColor:C.ink,
      dataLabelFontFace:font,dataLabelFontSize:13,showLegend:false,showTitle:false,
      title:'Historical eligible and scored headlines by company'});
    noteLine(s,'Live uses a moving window. Historical uses a fixed reference date and imported evidence only.');
  });

add('Can we trust generated financial intelligence?',105,'What happens when a draft fails a safeguard?',
  'Validation bounds format, references and numerical prose. Supporting evidence still needs review.',
  'Evaluate FinBERT, orchestration and generation using separate measurements.',
  'The prompt passes a bounded sample of titles, labels and recognized citation identifiers. Publisher content is untrusted input. The API requests structured JSON. Application validation checks fields, language, citations and detectable numerical prose. Python attaches the exact aggregate statistics and resolves citation links from saved evidence. Phase 7 captured a numerical guard failure with the reason “Numerical claims belong to the verified statistics.” The rejected draft can be repaired once with the original evidence and a correction instruction. If the repair fails, the report status records the failure and the existing analysis remains available. Citation existence and structural checks cannot tell whether the words in a valid headline support every interpretation.',
  'services/synthesis.py · agents/synthesis_nodes.py · Phase 7 raw output',s=>{
    flow(s,['Prepared evidence','Qwen3 JSON draft','Python validation','Accepted report'],X,2.02,12.0,.81);
    node(s,'One repair',6.88,3.24,2.78,.72);
    arrow(s,8.26,2.87,8.26,3.19);
    arrow(s,9.71,3.59,10.09,3.59);
    node(s,'Revalidate\nor record failure',10.13,3.24,2.52,.72,C.darkBlue);
    items(s,['Citation IDs resolve to stored evidence.','Verified figures come from the backend.',
      'Semantic factual support requires comparing each claim with its source.'],X,4.46,12,.54,18);
  });

add('Evaluating FinBERT on SEntFiN',90,'How well do predictions match the held-out reference labels?',
  'FinBERT reached 76.5% accuracy and 0.7687 macro F1 on 200 selected headlines.',
  'Check whether the workflow responds correctly to changing evidence state.',
  'The study stratified 200 single-entity headlines from SEntFiN: 60 negative, 68 neutral and 72 positive. Accuracy was 153 out of 200. Macro precision was 0.7794 and macro recall was 0.7696. Macro F1 gives each label equal weight. SEntFiN supplies an external reference rather than reusing Financial PhraseBank, which was used in FinBERT fine-tuning. Normalization found zero exact matches against the checked PhraseBank set. Semantic duplicates and broad training exposure remain possible. Positive to neutral was the largest error cell, with 22 cases. Reference item 7364 was positive, but FinBERT predicted neutral at 0.939 confidence. A single prediction’s confidence is not test-set accuracy.',
  'Phase 7 FinBERT metrics and exported confusion matrix · SEntFiN 1.0',s=>{
    image(s,figures+'/finbert_confusion_matrix.png',X,1.55,5.55,5.25);
    stat(s,'76.5%','Accuracy · 153 / 200',6.68,1.93,5.6);
    stat(s,'0.7687','Macro F1',6.68,3.12,5.6);
    items(s,['Macro precision 0.7794 · recall 0.7696','22 positive headlines predicted neutral',
      'Reference labels include 60 negative, 68 neutral, 72 positive'],6.68,4.46,5.85,.60,17);
  });

add('Evaluating adaptive orchestration',65,'Did predefined situations follow the expected branches?',
  'All five scenarios matched expected routes, including two controlled failure cases.',
  'Examine the quality of generated reports independently of routing correctness.',
  'The first three scenarios used real saved evidence and workflow execution. Existing Microsoft scores were reused, missing Microsoft scores were computed with FinBERT and empty Tesla evidence skipped generation. A controlled HTTP response simulated GDELT throttling. The agent preserved five scores, skipped follow-up and respected cooldown. A controlled Ollama reply used an unknown citation and then invalid repair JSON. The graph finalized a failed report without changing the saved evidence. Five of five means agreement with specified routing expectations in those conditions. It is not a model accuracy score or a claim of universal correctness.',
  'Phase 7 route expectations and saved agent_traces.json',s=>{
    stat(s,'5 / 5','Expected routes matched',X,2.03,3.60);
    table(s,['Scenario','Execution','Observed decision'],[
      ['Existing scores','Real','Reuse scores'],
      ['Missing scores','Real FinBERT','Score, then aggregate'],
      ['Empty evidence','Real','Skip synthesis'],
      ['GDELT HTTP 429','Controlled HTTP','Preserve evidence, skip follow-up'],
      ['Invalid LLM draft','Controlled Ollama','Repair once, then record failure'],
    ],4.34,1.80,[2.35,2.09,3.86],.64,15);
    noteLine(s,'Example recorded route   Inspect → aggregate → assess → prepare');
  });

add('Evaluating generative reliability',90,'What do valid citations tell us about factual support?',
  'One of five reports passed structural validation. Ten of fifteen reviewed entries were fully supported.',
  'Show why reusing a validated output matters for local inference.',
  'Five forced Microsoft generations made nine real calls including four repairs. All drafts parsed as JSON and all 70 citation ID occurrences referred to supplied evidence. One report passed and no repair added another accepted report. Numerical prose triggered every rejection. The AI-assisted human factual-grounding review covered 15 entries from three unique headlines, with some repeated claims. Three claims came from the accepted report and twelve from rejected drafts. Both groups included partial support. Ten were supported, four partial and one unsupported. Zero were contradicted or not assessable. Placeholders limited verification of quantities. The sample is small and uneven and cannot establish a statistically reliable group difference. The 93.33% at-least-partially-supported share is not factual accuracy. The later NVIDIA report passed after one repair in a separate demonstration.',
  'Phase 7 validation metrics and annotation worksheet · Phase 7.3 report is separate',s=>{
    label(s,'Structural outcomes',X,1.68,5.7);
    label(s,'Claim-level support',6.82,1.68,5.7);
    image(s,figures+'/qwen3_validation_outcomes.png',X,2.03,5.82,3.18);
    image(s,figures+'/qwen3_factual_grounding.png',6.82,2.03,5.82,3.18);
    text(s,'9 / 9 JSON drafts  ·  70 / 70 known citation IDs\n1 / 5 reports passed final validation',X,5.39,5.8,.78,
      {fontSize:17,bold:true});
    text(s,'10 supported  ·  4 partially supported\n1 unsupported  ·  15 entries reviewed',6.82,5.39,5.8,.78,
      {fontSize:17,bold:true});
    noteLine(s,'AI-assisted human review. Three unique headlines, repeated claims and limited numerical verification.');
  });

add('Computational efficiency through reuse',55,'What work did caching actually avoid?',
  'On the measured laptop, reuse avoided both repeated classification and repeated local generation.',
  'Show where users can see cached evidence, traces and reports in the dashboard.',
  'For FinBERT, the same five items were used in three paired warmed measurements. New scoring took a median 249.0 ms and cached predictions took 24.4 ms, a 10.2 times ratio. The Qwen3 comparison involved one accepted new generation at 17.83 seconds and three cache hits with a median 43.5 ms and zero additional chat calls. Cache requests still looked up model identity. The approximately 409 times ratio applies to that narrow comparison on one laptop. Failed generations were excluded from that ratio.',
  'Phase 7 cache_metrics.json · observed latency ratios on one laptop',s=>{
    image(s,figures+'/cache_performance_comparison.png',X,1.67,7.52,4.15);
    stat(s,'10.2×','FinBERT observed reuse ratio',8.47,1.93,4.06);
    text(s,'249.0 ms vs 24.4 ms · 3 pairs',8.47,3.19,4.1,.35,{fontSize:16});
    stat(s,'≈409×','Report reuse in this comparison',8.47,3.83,4.06);
    text(s,'17.83 s vs 43.5 ms · 1 new + 3 cached',8.47,5.10,4.13,.37,{fontSize:16});
    noteLine(s,'The panels use separate scales. The report comparison represents one successful new generation.');
  });

add('From architecture to application',45,'How can a reader inspect the evidence behind a result?',
  'The dashboard exposes the evidence window, scores, execution trace and source links.',
  'Follow a historical NVIDIA run from selection to the saved report.',
  'The historical overview identifies the company and selected evidence period. Market News shows dated documents and the original source. AI Agent exposes the actual sequence of executed nodes. Intelligence Reports presents verified counts, validated prose and citations. The Architecture tour explains source and model responsibilities. I will switch to the working dashboard and reproduce the NVIDIA cached run shown here.',
  'Actual Phase 7.3 historical dashboard capture',s=>{
    image(s,captures+'/08_historical_analysis/historical_market_analysis.png',X,1.66,7.10,5.19);
    items(s,['Overview and sentiment distribution','Financial news and source provenance','AI Agent execution trace',
      'Intelligence Reports and citations','Architecture tour and analysis modes'],8.06,2.00,4.53,.73,18);
  });

add('Demonstration of historical NVIDIA analysis',195,'Can the application reproduce the NVIDIA evidence and route?',
  'A cached-only run reuses 31 predictions and opens an existing validated report.',
  'Return to the question of what the workflow can decide by itself.',
  'Preflight. Use the README backup command to create data/phase8-1-presentation/defense.sqlite3 from the saved Phase 7.3 database. In terminal 1 set $env:MARKETPULSE_DATABASE_PATH = (Resolve-Path "data/phase8-1-presentation/defense.sqlite3").Path. Set $env:HF_HUB_OFFLINE = "1". Start .\\.venv\\Scripts\\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000. In terminal 2 run Set-Location frontend. Set $env:NEXT_TELEMETRY_DISABLED = "1" and $env:NEXT_PUBLIC_API_URL = "http://127.0.0.1:8000". Run npm.cmd run dev -- --hostname 127.0.0.1 --port 3000. Open http://localhost:3000/?ticker=NVDA. Choose Historical, December 6, 2026 UTC and 30 days. Open Market News to show original publication dates and URLs. In AI Agent set maximum documents to 50 and leave synthesis off. Run cached-only and inspect 31 reused predictions, zero new scores and no external collection. Open saved report d0d609da-09b3-4e47-b74c-cdd38641cbf6 in Intelligence Reports, then open a citation. Its first generation hit the numerical guard and its one repair passed. If services fail, show the historical overview on the preceding slide and the actual execution trace on this slide. The README lists the backup artifacts and the exact startup commands.',
  'Phase 7.3 saved NVIDIA demonstration · original cached trace',s=>{
    label(s,'Verified setup',X,1.83,5.1);
    text(s,'NVDA · Historical',X,2.19,5.4,.67,{fontSize:30,bold:true});
    items(s,['December 6, 2026 UTC · 30 days','50 maximum documents · cached only',
      '31 eligible and scored · 31 reused','Open the saved validated report and citations'],X,3.03,5.65,.61,17);
    image(s,captures+'/08_historical_analysis/historical_agent_execution.png',6.29,1.78,6.32,4.55);
    noteLine(s,'Fallback evidence is available in the actual overview and execution screenshots on slides 20–21.');
  });

add('How autonomous is MarketPulse AI?',120,'Is it an autonomous agent or an adaptively orchestrated workflow?',
  'The project exhibits bounded operational autonomy through deterministic, state-dependent orchestration.',
  'Invite questions about the model configuration, evaluation design or workflow graph.',
  'I began with the problem of turning incomplete financial coverage into traceable intelligence. The application observes the available evidence, chooses among allowed branches, handles failures, reuses results and terminates under explicit conditions. That is autonomy within the operational envelope. The user specifies the objective. The developer defines the actions, tools and routing conditions. The application has no mechanism for independent goal formation, free-form planning or learning its policy during a run. Definitions of autonomy differ, so I describe the observed capabilities and bounds rather than treating the label as a binary. The contribution is their integration: financial-domain NLP, state-dependent routing, grounded synthesis and reproducible offline analysis on a local laptop.',
  'System design · observed workflow traces · evaluation limitations',s=>{
    text(s,'Bounded operational autonomy',X,1.67,12,.78,{fontSize:39,bold:true,color:C.white});
    text(s,'Deterministic, state-dependent orchestration',X,2.49,12,.59,{fontSize:23,color:C.light});
    label(s,'What the workflow can decide',X,3.49,5.6,C.cyan);
    label(s,'Where autonomy is bounded',6.83,3.49,5.6,C.cyan);
    items(s,['Reuse scores or perform allowed actions','Respond to failures and stop explicitly'],X,3.88,5.65,.60,18,true);
    items(s,['The user defines the objective','The developer defines tools and routing policy'],6.83,3.88,5.65,.60,18,true);
    rule(s,X,5.37,12,C.darkLine);
    text(s,'An agentic workflow with predefined actions and termination conditions.',X,5.63,11.95,.49,
      {fontSize:23,bold:true,color:C.white});
  },{dark:true});

add('FinBERT technical configuration',65,'What belongs to the architecture versus project inference?',
  'The project pins pretrained weights and chooses only runtime settings.',
  'Open the Qwen3 runtime configuration if asked.',
  'The pinned local config declares absolute position embeddings, hidden width 768, intermediate width 3,072, 12 layers, 12 attention heads, and 512 positions. The model verification recorded 109,484,547 parameters. Architecturally it is BertForSequenceClassification, with labels ordered positive, negative and neutral. The Python application sets CPU, local safetensors, trust_remote_code=False, evaluation mode and inference_mode. Default batch padding, truncation and the configured 128-token maximum trade context for bounded resources. No training optimizer, epochs or learning rate were selected by this project.',
  'Pinned config.json · services/finbert.py · config.py · Phase 3 verification',s=>{
    table(s,['Group','Verified configuration'],[
      ['Model','ProsusAI/finbert · BertForSequenceClassification'],
      ['Pinned revision','0bc2ac10dda6929bcb1f77ccc43c7ec5c424f031'],
      ['Architecture','12 encoder layers · hidden size 768 · 12 heads · FFN size 3,072'],
      ['Parameters and positions','109,484,547 parameters · 512 maximum positions'],
      ['Application inference','CPU · batch size 8 · padding and truncation at 128 tokens'],
      ['Execution and output','Attention mask · eval() · inference_mode() · softmax over three labels'],
    ],X,1.80,[3.06,8.94],.65,16);
    noteLine(s,'The pinned weights use CC BY-NC-SA 4.0. The project performs inference only.');
  });

add('Qwen3 runtime and resource constraints',60,'Which settings were sent to Ollama and which came from the installed model?',
  'Package metadata, application settings and measured resource use are separate.',
  'Inspect the complete orchestration graph if asked.',
  'The installed manifest advertised 4.0B parameters, GGUF Q4_K_M and 2,497,293,803 bytes. Its saved digest was 0edcdef34593eac1aa2be9c7d06c432dcf81945adca5eca2f27662c18f168ba0. Ollama 0.40.21 served the model over loopback. The application specifies the options shown and explicitly disables streaming and thinking. Other sampling options such as top_p and top_k are omitted by the app, and no effective values were recorded. The Windows laptop had an i5-11400H, 15.84 GiB usable RAM and RTX 3050 Ti Laptop with 4,096 MiB VRAM. FinBERT ran on a CPU-only PyTorch build. After the Phase 7 run Ollama showed 2.34 GB in VRAM of a 3.53 GB allocation. The 19.15 tokens per second observation pertains to the single Phase 7 accepted report.',
  'Ollama manifest and post-run measurement · config.py · evaluation/RESULTS.md',s=>{
    table(s,['Setting or observation','Recorded value'],[
      ['Installed weight package','qwen3:4b-instruct · 4.0B · GGUF Q4_K_M · 2.497 GB'],
      ['Model digest','0edcdef34593eac1aa2be9c7d06c432dcf81945adca5eca2f27662c18f168ba0'],
      ['Request options','Temperature 0.2 · 4,096 context tokens · 512 output tokens'],
      ['Execution options','One repair · one generation slot · 120 s timeout default · think=false'],
      ['Laptop and placement','Core i5-11400H · 15.84 GiB RAM · RTX 3050 Ti Laptop · 4,096 MiB VRAM'],
      ['Observed performance','19.15 generated tokens/s · 2.34 GB VRAM of 3.53 GB allocated'],
    ],X,1.77,[3.15,8.85],.65,15);
    noteLine(s,'Other sampling options are unspecified by the app. No systematic optimization was performed.');
  });

add('Complete compiled LangGraph workflow',75,'Where do the actual nodes and transitions lead?',
  'The compiled graph contains 14 nodes, including start and end, and 21 transitions.',
  'Use the evaluation metric definitions for follow-up questions.',
  'The compiled graph contains 14 nodes including start and end, and 21 transitions. The transition table reproduces every outgoing edge in an editable format. Inspect selects stored, missing or collect-first routes. Both collection nodes return to inspection. Assess allows one eligible follow-up. Prepare can terminate or persist the evidence first. The saved-run entry chooses generation directly. Generate and repair either reach validation or finalize, depending on whether they can proceed. The validation state permits at most one repair, and finalization ends the graph. Phase 7.3 keeps the graph and sets historical requests to cached-only before execution.',
  'docs/agent-workflow.md · compiled figure 08b · backend.export_agent_graph',s=>{
    image(s,captures+'/04_orchestration_agentique/08b_graphe_langgraph_current.png',X,1.60,2.72,5.23);
    table(s,['Compiled node','Outgoing transitions'],[
      ['__start__','inspect_data, generate_synthesis'],
      ['inspect_data','aggregate, analyze_sentiment, collect'],
      ['collect / collect_follow_up','inspect_data from each'],
      ['analyze_sentiment','aggregate'],
      ['aggregate','assess_evidence'],
      ['assess_evidence','collect_follow_up, prepare_evidence'],
      ['prepare_evidence','__end__, persist_evidence'],
      ['persist_evidence','generate_synthesis'],
      ['generate_synthesis / repair_synthesis','validate_synthesis, finalize_report from each'],
      ['validate_synthesis','repair_synthesis, finalize_report'],
      ['finalize_report','__end__'],
    ],3.62,1.61,[3.85,5.13],.414,13);
    text(s,'14 nodes including start and end  /  21 transitions',3.62,6.76,8.95,.22,
      {fontSize:12,color:C.slate});
  });

add('Evaluation metrics and formulas',65,'How are the metrics derived?',
  'The classification metrics, per-document outputs and latency ratios use different denominators.',
  'Use the grounding example to distinguish reference validity from factual support.',
  'For each label, treat it as positive against the other labels. TP are correct predictions for that class, FP are predictions assigned to it incorrectly, and FN are reference examples assigned elsewhere. Accuracy is total correct divided by all items. Macro averaging gives each class equal weight. For the positive class, 48 were correct, 57 were predicted positive and 72 were annotated positive. Precision is 48/57 and recall is 48/72. A sentiment score is a signed probability difference and can be nonzero even with neutral argmax. Confidence reports the maximum probability. Cache speedup is new-operation latency divided by reuse latency under the paired setup where applicable.',
  'Phase 7 FinBERT metrics and cache benchmarks · services/finbert.py',s=>{
    table(s,['Metric','Definition'],[
      ['Accuracy','Correct / total = 153 / 200 = 76.5%'],
      ['Precision and recall','TP / (TP + FP)     and     TP / (TP + FN)'],
      ['F1 and macro averaging','2PR / (P + R)     and     unweighted mean across classes'],
      ['Sentiment score','P(positive) − P(negative)'],
      ['Confidence','max(P(positive), P(negative), P(neutral))'],
      ['Cache speedup','Latency for new computation / latency for reuse'],
    ],X,1.78,[3.20,8.80],.64,17);
    noteLine(s,'Positive-class example   Precision = 48 / 57 = 0.8421   ·   Recall = 48 / 72 = 0.6667');
  });

add('Evidence grounding and validation',65,'How can an accepted report still overinterpret a valid citation?',
  'The accepted Microsoft report contained a partially supported market comparison.',
  'Explain the date and cache rules that keep the historical demonstration reproducible.',
  'A Phase 7 reviewed claim treated a share price below its record high as underperformance relative to the broader market. The valid cited headline supported the distance from the record. To support the relative market claim we would need a benchmark and comparable period. This example is a paraphrase. The accepted report contained two fully supported and one partially supported claim in the worksheet. Rejected drafts contained eight supported, three partially supported and one unsupported claim. A draft can also use a correct numeric statement in the wrong place: the application owns all display statistics, so detectable numerical prose is rejected. One repair reuses the same evidence and adds validation feedback.',
  'Phase 7 claim_annotation_metrics.json · synthesis_raw_outputs.json',s=>{
    panelTitle(s,'A valid reference can support only part of a claim',X,1.80,11.8);
    table(s,['Check','What happened in the Phase 7 evidence'],[
      ['Citation ID','The supplied headline was correctly referenced.'],
      ['Semantic support','The headline described a price below its record. A market benchmark was missing.'],
      ['Numerical guard','Rejected drafts put detectable numerical prose in model-written fields.'],
      ['Repair and status','One repair uses the same evidence. The graph saves validated or failed status.'],
    ],X,2.43,[3.03,8.97],.68,17);
    noteLine(s,'Reviewed entries   Accepted 2 supported / 1 partial   ·   Rejected 8 supported / 3 partial / 1 unsupported');
  });

add('Historical time filtering and cache identity',60,'Which time and identity fields make historical reruns reproducible?',
  'Publication time determines historical eligibility and saved run identity scopes report reuse.',
  'Consult the pinned sources and reproduction documentation.',
  'An offset-bearing publication timestamp is normalized to UTC. A source date without a time retains a null timestamp and the original date. Import time records when the CSV was loaded and never substitutes for publication. The past reference date and the preceding 29 calendar days define the inclusive example window. The API rejects today and future historical dates. Live queries exclude imported items, and historical mode forces cached-only. Prediction reuse checks the document, exact text hash, model, revision and token limit. A validated report cache checks the saved run, evidence inputs, language, model digest and generation settings. A historical analysis of evidence alone is not a backtest.',
  'AnalysisWindow · sentiment_repository.py · report_repository.py · Phase 7.3 report',s=>{
    flow(s,['Nov 7 00:00 UTC','Publication window','Dec 6 end of day'],X,1.85,12.0,.71);
    table(s,['Field or cache','Rule'],[
      ['Publication vs import','Filter by original publication date. Store the import timestamp separately.'],
      ['Analysis mode','Live and imported evidence use separate scopes. Historical runs use cached-only.'],
      ['Prediction reuse','Match the document, text hash, model revision and token limit.'],
      ['Report reuse','Match the saved run, prompt inputs, language, digest and options.'],
    ],X,3.00,[3.38,8.62],.70,16);
  });

add('References and reproducibility',60,'Where can the methods, models and sources be checked?',
  'The implementation, references, measured outputs and local demo commands are traceable.',
  'Use the documentation to answer follow-up questions and reproduce the defense build.',
  'The paper links identify the model families and the SEntFiN reference data. ProsusAI supplies the exact weight family used by MarketPulse AI. The official LangGraph and Ollama links document the local orchestration and runtime interfaces. The dataset link points to the downloaded pinned Webz.io revision. The separate usage terms permit academic sentiment research while publisher rights still apply. The repository contains methods, original screenshots, the Phase 7 evaluation record, the Phase 7.3 reproduction steps and this presentation source. The final Phase 7.3 verification recorded 67 backend tests, three frontend tests, lint, TypeScript, production build, SQLite integrity and a clean foreign-key check.',
  'Clickable references · project results and reproduction documentation',s=>{
    const refs = [
      ['Devlin et al. · BERT',links.bert],['Araci · FinBERT',links.fin],['ProsusAI/finbert · model card',links.hf],
      ['Sinha et al. · SEntFiN 1.0',links.sent],['Yang et al. · Qwen3 Technical Report',links.qwen],
      ['LangGraph · documentation',links.graph],['Ollama · Chat API',links.ollama],
      ['GDELT · DOC 2.0 API',links.gdelt],['SEC · EDGAR APIs',links.sec],
      ['Webz.io · pinned archive and terms',links.webz],['MarketPulse AI · repository',links.repo],
      ['Phase 7 · evaluation results',links.repo+'/blob/main/evaluation/RESULTS.md'],
    ];
    refs.forEach(([title,url],i)=>{
      const x=i<6 ? X : 6.81;
      const y=1.84+(i%6)*.58;
      rule(s,x,y+0.48,5.78);
      text(s,title,x,y,5.77,.42,{fontSize:17,color:C.blue,hyperlink:{url}});
    });
    text(s,'Webz.io terms of use',X,5.74,5.7,.36,{fontSize:15,color:C.blue,hyperlink:{url:links.terms}});
    text(s,'Historical setup and demo commands',6.81,5.74,5.7,.36,{fontSize:15,color:C.blue,
      hyperlink:{url:links.repo+'/blob/main/docs/rapport/PHASE_7_3_HISTORICAL_ANALYSIS.md'}});
  });

function writeOutline() {
  const singleLine = value => value.replace(/\|/g,'\\|');
  const body = entries.slice(0,22).map(e=>`| ${e.number} | ${e.title} | ${duration(e.seconds)} | ${singleLine(e.ask)} | ${singleLine(e.takeaway)} | ${singleLine(e.transition)} |`).join('\n');
  const appendix = entries.slice(22).map(e=>`- ${e.number}. **${e.title}**. ${e.takeaway}`).join('\n');
  const content = `# MarketPulse AI presentation outline

${question}

The research objective is to design and evaluate a local workflow that transforms uneven financial coverage into traceable headline sentiment and evidence-grounded interpretation. The 30-minute plan reserves four minutes for slides 20–21. Appendix slides are outside that allocation.

| Slide | Title | Time | Question | Takeaway | Transition |
| --- | --- | ---: | --- | --- | --- |
${body}

## Historical NVIDIA demonstration

1. Start the local API and dashboard with the saved Phase 7.3 database.
2. Select NVDA, Historical, December 6, 2026 UTC and a 30-day lookback.
3. Open Market News to inspect publication dates, publisher and original article links.
4. Open AI Agent, set the maximum to 50 and run cached-only with synthesis off.
5. Show 31 reused predictions, zero new scores and the actual execution trace.
6. Open the saved validated report and inspect a citation. If local services fail, use the actual overview and execution screenshots on slides 20–21.

## Technical appendix

${appendix}
`;
  fs.writeFileSync(path.join(__dirname,'presentation_outline.md'),content,'utf8');
}

async function main() {
  if (entries.length !== 29 || entries.slice(0,22).reduce((sum,e)=>sum+e.seconds,0) !== 1800) {
    throw new Error('Expected 22 main slides totaling 30 minutes plus 7 appendix slides.');
  }
  const packageData = await deck.write({outputType:'nodebuffer'});
  const zip = await JSZip.loadAsync(packageData);
  const contentTypes = await zip.file('[Content_Types].xml').async('string');
  // PptxGenJS 4.0.1 emits a master override per slide, but writes only one master.
  const validTypes = contentTypes.replace(/<Override PartName="\/(ppt\/slideMasters\/slideMaster\d+\.xml)"[^>]*\/>/g,
    (override, part) => zip.file(part) ? override : '');
  zip.file('[Content_Types].xml',validTypes);
  const output = await zip.generateAsync({type:'nodebuffer',compression:'DEFLATE'});
  fs.writeFileSync(path.join(__dirname,'MarketPulse_AI_Presentation.pptx'),output);
  writeOutline();
}
main().catch(error=>{console.error(error);process.exitCode=1;});
