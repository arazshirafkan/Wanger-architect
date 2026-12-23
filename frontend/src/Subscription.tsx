import { useEffect, useState } from "react";
import { cancelMySubscription, getMySubscription, getSubscriptionPlans, startSubscriptionCheckout, type SubscriptionPlan, type SubscriptionState } from "./api";

type Lang = "en" | "fa";
type Props = { lang: Lang };

const copy = {
  en: {
    eyebrow:"ACCOUNT / BILLING", title:"Plans & subscription",
    intro:"Choose a workspace tier. Limits are enforced by the server, not by the interface.",
    current:"Current subscription", plans:"Available plans", free:"Free",
    descriptions:{free:"Core architecture workspace and a small AI allowance.",student:"Expanded learning and individual project capacity.",professional:"Higher limits for independent professional work.",studio:"The highest current limits for small teams and studios."},
    active:"Active", expired:"Expired", canceled:"Canceled", pending:"Pending",
    month:"per month", notPriced:"Price not announced", noCharge:"No payment provider is connected. No real charge can be made.",
    choose:"Select plan", currentPlan:"Current plan", cancel:"Cancel at period end",
    cancelQueued:"Cancellation is scheduled for the end of this period.",
    sandbox:"Sandbox activation", sandboxNote:"Sandbox only. No money is charged and this is not a real paid subscription.",
    unavailable:"International checkout is unavailable", loading:"Loading subscription…",
    error:"Could not load subscription details.", requests:"AI requests / month", tokens:"AI tokens / month",
    output:"Max output tokens", image:"Max image size", perMinute:"Requests / minute", spend:"Monthly AI spend cap", daily:"AI requests / day", dailyTokens:"AI tokens / day",
    period:"Current period ends", cancelConfirm:"Cancel this subscription at the end of the current period?",
  },
  fa: {
    eyebrow:"حساب / اشتراک", title:"پلن‌ها و اشتراک",
    intro:"سطح فضای کاری را انتخاب کن. محدودیت‌ها در سرور اعمال می‌شوند، نه صرفاً در رابط کاربری.",
    current:"اشتراک فعلی", plans:"پلن‌های موجود", free:"رایگان",
    descriptions:{free:"فضای کاری پایه معماری با سهمیه محدود دستیار هوشمند.",student:"ظرفیت بیشتر برای یادگیری و پروژه‌های شخصی.",professional:"محدودیت‌های بالاتر برای فعالیت حرفه‌ای مستقل.",studio:"بالاترین ظرفیت فعلی برای استودیوها و تیم‌های کوچک."},
    active:"فعال", expired:"منقضی", canceled:"لغوشده", pending:"در انتظار",
    month:"ماهانه", notPriced:"قیمت هنوز اعلام نشده", noCharge:"درگاه پرداخت متصل نیست و هیچ مبلغ واقعی دریافت نمی‌شود.",
    choose:"انتخاب پلن", currentPlan:"پلن فعلی", cancel:"لغو در پایان دوره",
    cancelQueued:"لغو اشتراک برای پایان دوره فعلی ثبت شده است.",
    sandbox:"فعال‌سازی آزمایشی", sandboxNote:"فقط محیط آزمایشی؛ هیچ پولی دریافت نمی‌شود و این اشتراک پولی واقعی نیست.",
    unavailable:"پرداخت بین‌المللی در دسترس نیست", loading:"در حال بارگذاری اشتراک…",
    error:"بارگذاری اطلاعات اشتراک ناموفق بود.", requests:"درخواست AI در ماه", tokens:"توکن AI در ماه",
    output:"حداکثر توکن خروجی", image:"حداکثر حجم تصویر", perMinute:"درخواست در دقیقه", spend:"سقف هزینه ماهانه AI", daily:"درخواست AI در روز", dailyTokens:"توکن AI در روز",
    period:"پایان دوره فعلی", cancelConfirm:"اشتراک در پایان دوره فعلی لغو شود؟",
  },
};

function formatLimit(value:number|string|undefined):string {
  if(value===undefined)return "—";
  if(typeof value==="number")return value.toLocaleString();
  return value;
}

export default function Subscription({lang}:Props) {
  const t=copy[lang];
  const [plans,setPlans]=useState<SubscriptionPlan[]>([]);
  const [subscription,setSubscription]=useState<SubscriptionState|null>(null);
  const [billingStatus,setBillingStatus]=useState("not_configured");
  const [notice,setNotice]=useState("");
  const [error,setError]=useState("");
  const [busy,setBusy]=useState(false);
  const [loading,setLoading]=useState(true);
  async function refresh() {
    setLoading(true);setError("");
    try {
      const [catalog,current]=await Promise.all([getSubscriptionPlans(),getMySubscription()]);
      setPlans(catalog.plans);setBillingStatus(catalog.billing_status);setSubscription(current.subscription);
    } catch(e) {setError(e instanceof Error?e.message:t.error);}
    finally {setLoading(false);}
  }
  useEffect(()=>{void refresh();},[]);
  async function choose(plan:"student"|"professional"|"studio") {
    setBusy(true);setError("");setNotice("");
    try {const result=await startSubscriptionCheckout(plan);setSubscription(result.subscription);setNotice(result.notice);}
    catch(e){setError(e instanceof Error?e.message:t.unavailable);}
    finally{setBusy(false);}
  }
  async function cancel() {
    if(!window.confirm(t.cancelConfirm))return;
    setBusy(true);setError("");setNotice("");
    try {const result=await cancelMySubscription();setSubscription(result.subscription);setNotice(result.notice);}
    catch(e){setError(e instanceof Error?e.message:t.error);}
    finally{setBusy(false);}
  }
  if(loading)return <div className="content"><p className="muted">{t.loading}</p></div>;
  const labels:Record<string,string>={free:t.free,student:"Student",professional:"Professional",studio:"Studio"};
  const statusLabels:Record<string,string>={active:t.active,free:t.free,expired:t.expired,canceled:t.canceled,pending:t.pending};
  return <div className="content subscription-page">
    <div className="section-title"><div><small>{t.eyebrow}</small><h2>{t.title}</h2><p>{t.intro}</p></div></div>
    {error&&<div className="error" role="alert">{error}</div>}
    {notice&&<div className="subscription-notice" role="status">{notice}</div>}
    <section className="subscription-current">
      <div><small>{t.current}</small><h3>{labels[subscription?.plan??"free"]??subscription?.plan}</h3>
        <span className="badge">{statusLabels[subscription?.status??"free"]??subscription?.status}</span>
        {subscription?.current_period_end&&<p>{t.period}: {new Date(subscription.current_period_end).toLocaleDateString(lang==="fa"?"fa-IR":"en-US")}</p>}
        {subscription?.cancel_at_period_end&&<p>{t.cancelQueued}</p>}
      </div>
      {subscription?.status==="active"&&subscription.plan!=="free"&&!subscription.cancel_at_period_end&&<button className="danger" disabled={busy} onClick={()=>void cancel()}>{t.cancel}</button>}
    </section>
    <div className="section-title"><div><small>WANGER TIERS</small><h2>{t.plans}</h2></div></div>
    <div className="subscription-grid">
      {plans.map(plan=><article className={"subscription-card"+(plan.id===subscription?.plan?" selected":"")} key={plan.id}>
        <small>{plan.id.toUpperCase()}</small><h3>{labels[plan.id]??plan.id}</h3><p>{t.descriptions[plan.id]}</p>
        <strong className="subscription-price">{plan.monthly_price&&plan.currency?plan.monthly_price+" "+plan.currency:t.notPriced}</strong>
        <ul>
          <li>{t.requests}: {formatLimit(plan.limits.ai_monthly_requests)}</li>
          <li>{t.tokens}: {formatLimit(plan.limits.ai_monthly_tokens)}</li>
          <li>{t.output}: {formatLimit(plan.limits.ai_max_output_tokens)}</li>
          <li>{t.image}: {Math.round(Number(plan.limits.max_image_bytes??0)/1024/1024)} MB</li>
          <li>{t.perMinute}: {formatLimit(plan.limits.ai_requests_per_minute)}</li>\n          <li>{t.daily}: {formatLimit(plan.limits.ai_daily_requests)}</li>\n          <li>{t.dailyTokens}: {formatLimit(plan.limits.ai_daily_tokens)}</li>\n          <li>{t.spend}: ${formatLimit(plan.limits.ai_monthly_spend_usd)}</li>
        </ul>
        {plan.id==="free"?<span className="muted">{t.currentPlan}</span>:<button className="primary" disabled={busy||billingStatus==="not_configured"||plan.id===subscription?.plan} onClick={()=>void choose(plan.id as "student"|"professional"|"studio")}>{busy?t.loading:t.choose}</button>}
      </article>)}
    </div>
    <p className="subscription-footnote">{t.noCharge} {billingStatus==="sandbox_available"?t.sandboxNote:""}</p>
  </div>;
}
