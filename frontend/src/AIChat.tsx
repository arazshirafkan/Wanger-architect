import { useEffect, useState, type FormEvent } from "react";
import {
  createAIConversation,
  getAICatalog,
  type AIModelCatalog,
  deleteAIConversation,
  deleteAllAIConversations,
  getAIConversation,
  listAIConversations,
  sendAIMessage,
  type AIConversationDetail,
  type AIConversationSummary,
} from "./api";
import AIDesignTools from "./AIDesignTools";

type Lang = "en" | "fa";

const copy = {
  en: {
    title: "AI Architect",
    intro: "Preliminary architectural guidance. Verify safety-critical decisions with a qualified professional.",
    newChat: "New conversation",
    history: "Your conversations",
    prompt: "Describe what you are working on…",
    send: "Send",
    external: "I consent to sending this message to the configured external AI provider for processing.",
    save: "I want Wanger to save this conversation in my account for the configured retention period, so I can return to it.",
    retention: "Saved conversations expire after",
    days: "days. You can delete one or all at any time.",
    delete: "Delete",
    deleteAll: "Delete all history",
    noHistory: "No saved conversations yet.",
    empty: "Start a new conversation or select one from your history.",
    confirmOne: "Delete this conversation and all its messages?",
    confirmAll: "Permanently delete all saved AI conversations?",
    loading: "Loading conversations…",
    disclaimer: "AI responses are educational and preliminary, not certified design, structural approval or code-compliance advice.",
    saveRequired: "To create a saved conversation, both consent boxes must be selected.",
    newRequired: "Select both consents before starting a saved conversation.",
    error: "The request could not be completed.",
    model: "AI model", plan: "Current plan", provider: "Configured provider", rpm: "requests/min", daily: "daily requests", dailyTokens: "daily tokens", dailySpend: "daily spend", monthlyTokens: "monthly tokens", spent: "spent", used: "used", unavailable: "AI is not enabled. Provider configuration and budget approval are required.",
  },
  fa: {
    title: "معمار هوشمند",
    intro: "راهنمایی معماری مقدماتی است. تصمیم‌های مرتبط با ایمنی را با متخصص واجد صلاحیت بررسی کن.",
    newChat: "گفت‌وگوی جدید",
    history: "گفت‌وگوهای ذخیره‌شده",
    prompt: "موضوع یا مسئله معماری خود را توضیح بده…",
    send: "ارسال",
    external: "با ارسال این پیام به ارائه‌دهنده خارجی AI پیکربندی‌شده برای پردازش موافقم.",
    save: "می‌خواهم وانگر این گفت‌وگو را تا پایان مدت نگهداری تنظیم‌شده در حسابم ذخیره کند تا بعداً به آن برگردم.",
    retention: "گفت‌وگوهای ذخیره‌شده پس از",
    days: "روز منقضی می‌شوند. هر زمان می‌توانی یک مورد یا همه را حذف کنی.",
    delete: "حذف",
    deleteAll: "حذف همه تاریخچه",
    noHistory: "هنوز گفت‌وگوی ذخیره‌شده‌ای وجود ندارد.",
    empty: "گفت‌وگوی جدیدی آغاز کن یا یکی از تاریخچه را انتخاب کن.",
    confirmOne: "این گفت‌وگو و تمام پیام‌هایش حذف شود؟",
    confirmAll: "تمام گفت‌وگوهای ذخیره‌شده AI برای همیشه حذف شوند؟",
    loading: "در حال بارگذاری گفت‌وگوها…",
    disclaimer: "پاسخ‌های AI آموزشی و مقدماتی هستند و تأییدیه طراحی، سازه یا انطباق با مقررات محسوب نمی‌شوند.",
    saveRequired: "برای ایجاد گفت‌وگوی ذخیره‌شده، انتخاب هر دو رضایت الزامی است.",
    newRequired: "پیش از شروع گفت‌وگوی ذخیره‌شده، هر دو رضایت را انتخاب کن.",
    error: "انجام درخواست ممکن نشد.",
    model: "مدل هوش مصنوعی", plan: "پلن فعلی", provider: "ارائه‌دهنده پیکربندی‌شده", rpm: "درخواست/دقیقه", daily: "درخواست روزانه", dailyTokens: "توکن روزانه", dailySpend: "هزینه روزانه", monthlyTokens: "توکن ماهانه", spent: "مصرف هزینه", used: "مصرف‌شده", unavailable: "هوش مصنوعی فعال نیست. پیکربندی ارائه‌دهنده و تأیید بودجه لازم است.",
  },
};

export default function AIChat({ lang }: { lang: Lang }) {
  const t = copy[lang];
  const [items, setItems] = useState<AIConversationSummary[]>([]);
  const [catalog, setCatalog] = useState<AIModelCatalog | null>(null);
  const [modelId, setModelId] = useState("");
  const [active, setActive] = useState<AIConversationDetail | null>(null);
  const [prompt, setPrompt] = useState("");
  const [externalConsent, setExternalConsent] = useState(false);
  const [saveConsent, setSaveConsent] = useState(false);
  const [retentionDays, setRetentionDays] = useState(30);
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function refresh() {
    const result = await listAIConversations();
    setItems(result.items);
    setRetentionDays(result.retention_days);
    try {
      const available = await getAICatalog();
      setCatalog(available);
      setModelId(current => current || available.models.find(item => item.default)?.id || available.models[0]?.id || "");
    } catch { setCatalog(null); }
  }

  useEffect(() => {
    void refresh().catch((e: unknown) => setError(e instanceof Error ? e.message : t.error))
      .finally(() => setLoading(false));
  }, []);

  async function openConversation(id: string) {
    setBusy(true);
    setError("");
    try {
      setActive(await getAIConversation(id));
      setExternalConsent(false);
      setSaveConsent(true);
    } catch (e) {
      setError(e instanceof Error ? e.message : t.error);
    } finally {
      setBusy(false);
    }
  }

  function newConversation() {
    setActive(null);
    setPrompt("");
    setExternalConsent(false);
    setSaveConsent(false);
    setError("");
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const value = prompt.trim();
    if (!value || busy) return;
    if (!externalConsent || (!active && !saveConsent)) {
      setError(t.newRequired);
      return;
    }
    setBusy(true);
    setError("");
    try {
      const turn = active
        ? await sendAIMessage(active.id, value, externalConsent, modelId || undefined)
        : await createAIConversation(value, externalConsent, saveConsent, modelId || undefined);
      if (active) {
        setActive({
          ...active,
          updated_at: new Date().toISOString(),
          expires_at: turn.expires_at,
          messages: [...active.messages, turn.user_message, turn.assistant_message],
        });
      } else {
        setActive({
          id: turn.conversation_id,
          title: turn.title,
          created_at: new Date().toISOString(),
          updated_at: new Date().toISOString(),
          expires_at: turn.expires_at,
          messages: [turn.user_message, turn.assistant_message],
        });
      }
      setPrompt("");
      setExternalConsent(false);
      await refresh();
    } catch (e) {
      setError(e instanceof Error ? e.message : t.error);
    } finally {
      setBusy(false);
    }
  }

  async function removeOne(id: string) {
    if (!window.confirm(t.confirmOne)) return;
    setBusy(true);
    try {
      await deleteAIConversation(id);
      if (active?.id === id) setActive(null);
      await refresh();
    } catch (e) {
      setError(e instanceof Error ? e.message : t.error);
    } finally {
      setBusy(false);
    }
  }

  async function removeAll() {
    if (!window.confirm(t.confirmAll)) return;
    setBusy(true);
    try {
      await deleteAllAIConversations();
      setItems([]);
      setActive(null);
    } catch (e) {
      setError(e instanceof Error ? e.message : t.error);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="content ai-page">
      <div className="section-title">
        <div>
          <small>WANGER / AI</small>
          <h2>{t.title}</h2>
          <p>{t.intro}</p>
          {catalog && <p className="ai-plan-line">{t.provider}: <b>{catalog.provider}</b> · {t.plan}: <b>{catalog.current_plan.id}</b> · {catalog.current_plan.requests_per_minute} {t.rpm} · {catalog.current_plan.daily_requests} {t.daily} · {catalog.current_plan.monthly_requests} requests/month · {catalog.usage.daily_requests}/{catalog.current_plan.daily_requests} {t.daily} today · {catalog.usage.daily_tokens.toLocaleString()}/{catalog.current_plan.daily_tokens.toLocaleString()} {t.dailyTokens} · ${catalog.usage.daily_spend_usd}/${catalog.current_plan.daily_spend_usd} {t.dailySpend} · {catalog.usage.monthly_requests}/{catalog.current_plan.monthly_requests} requests · {catalog.usage.monthly_tokens.toLocaleString()}/{catalog.current_plan.monthly_tokens.toLocaleString()} {t.monthlyTokens} · ${catalog.usage.monthly_spend_usd} {t.spent} / ${catalog.current_plan.monthly_spend_usd}</p>}
        </div>
        <button className="primary compact" onClick={newConversation}>{t.newChat}</button>
      </div>
      {error && <div className="error">{error}</div>}
      {catalog && !catalog.enabled && <div className="error ai-disabled">{t.unavailable}</div>}
      <div className="ai-layout">
        <aside className="ai-history">
          <div className="ai-history-head">
            <b>{t.history}</b>
            {items.length > 0 && <button className="link danger-link" onClick={() => void removeAll()} disabled={busy}>{t.deleteAll}</button>}
          </div>
          {loading ? <p className="muted">{t.loading}</p> : items.length === 0 ? <p className="muted">{t.noHistory}</p> :
            items.map(item => (
              <div className={active?.id === item.id ? "ai-history-item selected" : "ai-history-item"} key={item.id}>
                <button onClick={() => void openConversation(item.id)} disabled={busy}>{item.title || t.title}</button>
                <button className="link danger-link" onClick={() => void removeOne(item.id)} disabled={busy} aria-label={t.delete}>×</button>
              </div>
            ))}
          <small className="ai-retention">{t.retention} {retentionDays} {t.days}</small>
        </aside>
        <section className="ai-chat-panel">
          <div className="ai-messages" aria-live="polite">
            {active ? active.messages.map(message => (
              <article className={"ai-message " + message.role} key={message.id}>
                <small>{message.role === "user" ? (lang === "fa" ? "شما" : "You") : t.title}</small>
                <p>{message.content}</p>
              </article>
            )) : <div className="empty"><strong>✳</strong><p>{t.empty}</p></div>}
            <p className="disclaimer">{t.disclaimer}</p>
          </div>
          <form className="ai-composer" onSubmit={e => void submit(e)}>
            {catalog?.models.length ? <label className="ai-model-select">{t.model}<select value={modelId} onChange={e=>setModelId(e.target.value)}>{catalog.models.map(model=><option key={model.id} value={model.id}>{model.id}{model.vision?" · vision":""} · ${model.input_price_per_million ?? "?"}/${model.output_price_per_million ?? "?"} per 1M tokens</option>)}</select></label> : null}
            <textarea rows={3} maxLength={8000} value={prompt} onChange={e => setPrompt(e.target.value)} placeholder={t.prompt} required />
            <label className="ai-consent"><input type="checkbox" checked={externalConsent} onChange={e => setExternalConsent(e.target.checked)} />{t.external}</label>
            {!active && <label className="ai-consent"><input type="checkbox" checked={saveConsent} onChange={e => setSaveConsent(e.target.checked)} />{t.save}</label>}
            <button className="primary" type="submit" disabled={busy || catalog?.enabled === false || !prompt.trim() || !externalConsent || (!active && !saveConsent)}>{busy ? "…" : t.send}</button>
          </form>
        </section>
      </div>
      {catalog?.enabled && <AIDesignTools lang={lang} catalog={catalog} modelId={modelId} />}
    </div>
  );
}
