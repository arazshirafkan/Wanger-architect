import type { ReactNode } from "react";
type Lang="en"|"fa";
type Destination="calculators"|"projects"|"documents"|"history"|"ai"|"account";
const copy={
 en:{
  title:"Help & user guide",intro:"A practical guide to getting useful work done in Wanger Architect.",
  workspace:"Your workspace",workspaceText:"Use the left navigation to move between the dashboard, calculators, saved calculation history, AI Architect, projects, documents and account settings.",
  projects:"Projects & planning",projectsText:"Create a project, set its location and dates, then add notes, subprojects and tasks. Track priorities, deadlines, estimated effort and actual hours. Archive a project when it is no longer active.",
  calculations:"Calculators",calculationsText:"Choose one of the architectural tools, enter values with the displayed units and review the result, formula, steps, warnings and assumptions. Save results to your history or use your browser's print dialog to save a PDF. Preliminary estimates are not code or structural approval.",
  documents:"Documents & files",documentsText:"Upload PDF, JPEG, PNG or WebP files up to 20 MiB each. Associate a file with a project, preview it, extract searchable text, run OCR, review drawing-text candidates and restore an earlier version as a new latest version. Drawing analysis is heuristic, not CAD/BIM geometry.",
  ai:"AI Architect",aiText:"AI availability depends on server configuration and plan limits. Review the displayed model, usage and consent controls before sending a prompt or image. Do not upload confidential material unless you have permission and understand the configured retention policy.",
  account:"Account & security",accountText:"Your Wanger account is shared across supported channels. Review active sessions and revoke sessions you no longer recognize. Never share sign-in codes or tokens.",
  accessibility:"Keyboard & accessibility",accessText:"Use Tab and Shift+Tab to move through controls, Enter or Space to activate buttons, and the visible focus outline to track your position. Browser zoom works up to 200%. On small screens, swipe the navigation strip horizontally. Respect reduced-motion settings.",
  privacy:"Privacy and limitations",privacyText:"Projects, calculations and files are scoped to your account. Automated tests use simulated providers and sample data; they do not prove live Google, Telegram, cloud-storage or AI-provider acceptance. Check project requirements with qualified professionals.",
  quick:"Open a workspace section",openProjects:"Projects",openCalc:"Calculators",openDocs:"Documents",openAI:"AI Architect",openAccount:"Account",
  support:"Troubleshooting",supportText:"If a section does not load, check your connection and sign-in state, then reopen that section. If a file preview fails, confirm the file type and size. Contact your workspace administrator with the error text, never with a password or access token.",
 },
 fa:{
  title:"راهنما و آموزش استفاده",intro:"راهنمای عملی برای استفاده مؤثر از وانگر آرشیتکت.",
  workspace:"فضای کاری",workspaceText:"از نوار پیمایش برای جابه‌جایی بین داشبورد، محاسبات، تاریخچه محاسبات، معمار هوشمند، پروژه‌ها، اسناد و تنظیمات حساب استفاده کن.",
  projects:"پروژه‌ها و برنامه‌ریزی",projectsText:"پروژه بساز، موقعیت و تاریخ‌های آن را تعیین کن و سپس یادداشت، زیرپروژه و وظیفه اضافه کن. اولویت، موعد، ساعت تخمینی و ساعت واقعی را پیگیری کن. وقتی پروژه فعال نیست آن را بایگانی کن.",
  calculations:"ابزارهای محاسباتی",calculationsText:"یکی از ابزارهای معماری را انتخاب کن، مقادیر را با واحدهای نمایش‌داده‌شده وارد کن و نتیجه، فرمول، مراحل، هشدارها و فرضیات را بررسی کن. نتیجه را در تاریخچه ذخیره کن یا از پنجره چاپ مرورگر برای ذخیره PDF استفاده کن. برآورد اولیه به معنی تأیید مقررات یا طراحی سازه نیست.",
  documents:"اسناد و فایل‌ها",documentsText:"فایل PDF، JPEG، PNG یا WebP تا حداکثر ۲۰ مگابایت بارگذاری کن. فایل را به پروژه متصل کن، پیش‌نمایش بگیر، متن قابل جست‌وجو استخراج کن، OCR اجرا کن، نشانه‌های متنی نقشه را بررسی کن و در صورت نیاز نسخه قبلی را به‌عنوان نسخه جدید بازیابی کن. تحلیل نقشه ابتکاری و متنی است، نه هندسه CAD/BIM.",
  ai:"معمار هوشمند",aiText:"دسترسی AI به پیکربندی سرور و محدودیت پلن وابسته است. پیش از ارسال متن یا تصویر، مدل، میزان مصرف و کنترل رضایت را بررسی کن. محتوای محرمانه را بدون مجوز و آگاهی از سیاست نگهداری داده بارگذاری نکن.",
  account:"حساب و امنیت",accountText:"حساب وانگر در کانال‌های پشتیبانی‌شده مشترک است. نشست‌های فعال را بررسی و نشست‌های ناشناس را لغو کن. کد ورود و توکن را با کسی به اشتراک نگذار.",
  accessibility:"صفحه‌کلید و دسترس‌پذیری",accessText:"با Tab و Shift+Tab بین کنترل‌ها حرکت کن؛ با Enter یا Space دکمه‌ها را فعال کن و از کادر فوکوس برای تشخیص محل فعلی استفاده کن. بزرگ‌نمایی مرورگر تا ۲۰۰٪ پشتیبانی می‌شود. در صفحه کوچک، نوار پیمایش را افقی جابه‌جا کن. تنظیم کاهش حرکت دستگاه رعایت می‌شود.",
  privacy:"حریم خصوصی و محدودیت‌ها",privacyText:"پروژه‌ها، محاسبات و فایل‌ها به حساب کاربری محدود هستند. تست‌های خودکار از ارائه‌دهندگان شبیه‌سازی‌شده و داده نمونه استفاده می‌کنند و تأیید واقعی Google، تلگرام، فضای ابری یا ارائه‌دهنده AI نیستند. الزامات پروژه را با متخصص واجد صلاحیت بررسی کن.",
  quick:"رفتن به بخش‌ها",openProjects:"پروژه‌ها",openCalc:"محاسبات",openDocs:"اسناد",openAI:"معمار هوشمند",openAccount:"حساب کاربری",
  support:"رفع مشکل",supportText:"اگر بخشی بارگذاری نشد، اتصال و وضعیت ورود را بررسی و آن بخش را دوباره باز کن. اگر پیش‌نمایش فایل خطا داد، نوع و حجم فایل را بررسی کن. متن خطا را بدون رمز عبور یا توکن به مدیر فضای کار بده.",
 }
};
export default function HelpCenter({lang,onNavigate}:{lang:Lang;onNavigate:(page:Destination)=>void}){
 const t=copy[lang];
 const Section=({title,children}:{title:string;children:ReactNode})=><section className="guide-card"><h2>{title}</h2><p>{children}</p></section>;
 return <div className="content help-page">
  <div className="section-title"><div><small>WANGER / HELP CENTER</small><h2>{t.title}</h2><p>{t.intro}</p></div></div>
  <div className="guide-grid">
   <Section title={t.workspace}>{t.workspaceText}</Section>
   <Section title={t.projects}>{t.projectsText}</Section>
   <Section title={t.calculations}>{t.calculationsText}</Section>
   <Section title={t.documents}>{t.documentsText}</Section>
   <Section title={t.ai}>{t.aiText}</Section>
   <Section title={t.account}>{t.accountText}</Section>
   <Section title={t.accessibility}>{t.accessText}</Section>
   <Section title={t.privacy}>{t.privacyText}</Section>
   <Section title={t.support}>{t.supportText}</Section>
  </div>
  <section className="guide-actions"><h2>{t.quick}</h2><div>
   <button onClick={()=>onNavigate("projects")}>{t.openProjects} ↗</button>
   <button onClick={()=>onNavigate("calculators")}>{t.openCalc} ↗</button>
   <button onClick={()=>onNavigate("documents")}>{t.openDocs} ↗</button>
   <button onClick={()=>onNavigate("ai")}>{t.openAI} ↗</button>
   <button onClick={()=>onNavigate("account")}>{t.openAccount} ↗</button>
  </div></section>
 </div>;
}
