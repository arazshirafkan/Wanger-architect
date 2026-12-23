import { useState, type FormEvent } from "react";
import {
  analyzeAIImage,
  compareAIDesignDecisions,
  createAIDesignBrief,
  type AIModelCatalog,
} from "./api";

type Lang = "en" | "fa";
type Mode = "brief" | "decision" | "image";

const text = {
  en: {
    brief:"Design Brief", decision:"Design decisions", image:"Image analysis",
    project:"Project type", location:"Project location (optional)", area:"Site area (m², optional)",
    users:"Users and occupants", goals:"Project goals", spaces:"Known spaces (comma separated)",
    constraints:"Constraints", question:"Design question", options:"Options (one per line)",
    criteria:"Criteria (one per line)", evidence:"Known evidence", unknowns:"Unknowns (one per line)",
    prompt:"What should be analyzed in this image?", upload:"Choose JPEG, PNG or WebP",
    consent:"I explicitly consent to sending this content to the configured external AI provider.",
    generate:"Generate", analyze:"Analyze", working:"Working…", noVision:"No vision-capable model is configured.",
    result:"Result", invalid:"Complete the required fields and consent before submitting.",
    language:"Output language", automatic:"Automatic", copy:"Copy result", weights:"Criterion weights (JSON, optional)",
  },
  fa: {
    brief:"تولید Design Brief", decision:"مقایسه تصمیم‌های طراحی", image:"تحلیل تصویر معماری",
    project:"نوع پروژه", location:"موقعیت پروژه (اختیاری)", area:"مساحت زمین (مترمربع، اختیاری)",
    users:"کاربران و ساکنان", goals:"اهداف پروژه", spaces:"فضاهای شناخته‌شده (با ویرگول جدا شوند)",
    constraints:"محدودیت‌ها", question:"پرسش طراحی", options:"گزینه‌ها (هر گزینه در یک خط)",
    criteria:"معیارها (هر معیار در یک خط)", evidence:"شواهد موجود", unknowns:"موارد نامشخص (هر مورد در یک خط)",
    prompt:"چه مواردی در این تصویر تحلیل شوند؟", upload:"انتخاب تصویر JPEG، PNG یا WebP",
    consent:"با ارسال صریح این محتوا به ارائه‌دهنده خارجی AI پیکربندی‌شده موافقم.",
    generate:"تولید", analyze:"تحلیل", working:"در حال پردازش…", noVision:"هیچ مدل دارای قابلیت بینایی پیکربندی نشده است.",
    result:"نتیجه", invalid:"فیلدهای الزامی و رضایت پردازش خارجی را تکمیل کن.",
    language:"زبان خروجی", automatic:"خودکار", copy:"کپی نتیجه", weights:"وزن معیارها (JSON، اختیاری)",
  },
};

export default function AIDesignTools({lang, catalog, modelId}:{lang:Lang;catalog:AIModelCatalog|null;modelId:string}) {
  const t=text[lang];
  const [mode,setMode]=useState<Mode>("brief");
  const [busy,setBusy]=useState(false);
  const [consent,setConsent]=useState(false);
  const [language,setLanguage]=useState<"auto"|"fa"|"en">("auto");
  const [project,setProject]=useState("Residential building");
  const [location,setLocation]=useState("");
  const [area,setArea]=useState("");
  const [users,setUsers]=useState("");
  const [goals,setGoals]=useState("");
  const [spaces,setSpaces]=useState("");
  const [constraints,setConstraints]=useState("");
  const [question,setQuestion]=useState("");
  const [options,setOptions]=useState("");
  const [criteria,setCriteria]=useState("Function\nCirculation\nDaylight\nPrivacy\nCost");
  const [weights,setWeights]=useState("{}");
  const [evidence,setEvidence]=useState("");
  const [unknowns,setUnknowns]=useState("");
  const [file,setFile]=useState<File|null>(null);
  const [imagePrompt,setImagePrompt]=useState("Describe visible architectural elements, spatial organization, lighting and uncertainties.");
  const [result,setResult]=useState<Record<string,unknown>|null>(null);
  const [resultText,setResultText]=useState("");
  const [error,setError]=useState("");

  async function submit(event:FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if(busy||!consent){setError(t.invalid);return;}
    setBusy(true);setError("");setResult(null);
    try {
      let output:Record<string,unknown>;
      if(mode==="brief") {
        if(!project.trim()||!users.trim()||!goals.trim())throw new Error(t.invalid);
        output=await createAIDesignBrief({
          project_type:project,project_location:location||undefined,
          site_area_m2:area?Number(area):undefined,users_and_occupants:users,goals,
          known_spaces:spaces.split(",").map(x=>x.trim()).filter(Boolean),
          constraints,language,model_id:modelId||undefined,consent_to_external_processing:true,
        });
      } else if(mode==="decision") {
        const optionList=options.split("\n").map(x=>x.trim()).filter(Boolean);
        const criteriaList=criteria.split("\n").map(x=>x.trim()).filter(Boolean);
        if(!question.trim()||optionList.length<2||criteriaList.length===0)throw new Error(t.invalid);
        output=await compareAIDesignDecisions({
          design_question:question,options:optionList,criteria:criteriaList,
          criterion_weights:JSON.parse(weights) as Record<string,number>,known_evidence:evidence,
          unknowns:unknowns.split("\n").map(x=>x.trim()).filter(Boolean),
          language,model_id:modelId||undefined,consent_to_external_processing:true,
        });
      } else {
        if(!file)throw new Error(t.invalid);
        const visionModel=catalog?.models.find(x=>x.id===modelId&&x.vision);
        if(!visionModel)throw new Error(t.noVision);
        output=await analyzeAIImage(file,imagePrompt,true,modelId,language);
      }
      setResult(output);setResultText(JSON.stringify(output,null,2));setConsent(false);
    } catch(e) {setError(e instanceof Error?e.message:t.invalid);}
    finally {setBusy(false);}
  }

  return <section className="ai-design-tools">
    <div className="ai-tool-tabs">
      <button type="button" className={mode==="brief"?"primary compact":"compact"} onClick={()=>{setMode("brief");setResult(null);setError("");}}>{t.brief}</button>
      <button type="button" className={mode==="decision"?"primary compact":"compact"} onClick={()=>{setMode("decision");setResult(null);setError("");}}>{t.decision}</button>
      <button type="button" className={mode==="image"?"primary compact":"compact"} onClick={()=>{setMode("image");setResult(null);setError("");}}>{t.image}</button>
    </div>
    <form className="ai-tool-form" onSubmit={e=>void submit(e)}>
      <label>{t.language}<select value={language} onChange={e=>setLanguage(e.target.value as "auto"|"fa"|"en")}><option value="auto">{t.automatic}</option><option value="fa">فارسی</option><option value="en">English</option></select></label>
      {mode==="brief"&&<>
        <label>{t.project}<input value={project} onChange={e=>setProject(e.target.value)} required maxLength={120}/></label>
        <label>{t.location}<input value={location} onChange={e=>setLocation(e.target.value)} maxLength={240}/></label>
        <label>{t.area}<input type="number" min="0.01" max="10000000" step="any" value={area} onChange={e=>setArea(e.target.value)}/></label>
        <label>{t.users}<textarea value={users} onChange={e=>setUsers(e.target.value)} required maxLength={3000}/></label>
        <label>{t.goals}<textarea value={goals} onChange={e=>setGoals(e.target.value)} required maxLength={4000}/></label>
        <label>{t.spaces}<input value={spaces} onChange={e=>setSpaces(e.target.value)}/></label>
        <label>{t.constraints}<textarea value={constraints} onChange={e=>setConstraints(e.target.value)} maxLength={4000}/></label>
      </>}
      {mode==="decision"&&<>
        <label>{t.question}<textarea value={question} onChange={e=>setQuestion(e.target.value)} required maxLength={3000}/></label>
        <label>{t.options}<textarea value={options} onChange={e=>setOptions(e.target.value)} required maxLength={3000}/></label>
        <label>{t.criteria}<textarea value={criteria} onChange={e=>setCriteria(e.target.value)} required maxLength={1000}/></label>
        <label>{t.weights}<textarea value={weights} onChange={e=>setWeights(e.target.value)} maxLength={1000}/></label>
        <label>{t.evidence}<textarea value={evidence} onChange={e=>setEvidence(e.target.value)} maxLength={5000}/></label>
        <label>{t.unknowns}<textarea value={unknowns} onChange={e=>setUnknowns(e.target.value)} maxLength={2000}/></label>
      </>}
      {mode==="image"&&<>
        {catalog?.models.some(x=>x.vision&&x.id===modelId)?<label>{t.upload}<input type="file" accept="image/jpeg,image/png,image/webp" onChange={e=>setFile(e.target.files?.[0]??null)} required/></label>:<p className="muted">{t.noVision}</p>}
        <label>{t.prompt}<textarea value={imagePrompt} onChange={e=>setImagePrompt(e.target.value)} required maxLength={3000}/></label>
      </>}
      <label className="ai-consent"><input type="checkbox" checked={consent} onChange={e=>setConsent(e.target.checked)}/>{t.consent}</label>
      <button className="primary" type="submit" disabled={busy||!consent}>{busy?t.working:(mode==="image"?t.analyze:t.generate)}</button>
    </form>
    {error&&<div className="error">{error}</div>}
    {result&&<div className="ai-tool-result"><b>{t.result}</b><textarea className="ai-editable-result" rows={18} value={resultText} onChange={e=>setResultText(e.target.value)}/><button type="button" className="compact" onClick={()=>void navigator.clipboard.writeText(resultText)}>{t.copy}</button></div>}
  </section>;
}
