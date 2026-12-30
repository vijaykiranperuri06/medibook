import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import api, { errorMessage } from "../../api.js";
import { useAuth } from "../../context/AuthContext.jsx";
import { useCart } from "../../context/CartContext.jsx";
import { formatINR, initials } from "../../utils.js";
import Icon from "../Icon.jsx";
import { useToast } from "../Toast.jsx";
import { deleteChat, loadChats, newChatId, saveChat } from "./chatStore.js";
import { LANGS, LAST_RX, siriText } from "./siriText.js";
import { canListen, canSpeak, listen, speak, stopSpeaking, voiceFor } from "./voice.js";

const NAME = "Siri";
const MAX_FILE_MB = 5;

// small helpers for remembering settings in this browser
const pref = {
  get(key, fallback) {
    try {
      const v = window.localStorage.getItem(`medibook.siri.${key}`);
      return v === null ? fallback : JSON.parse(v);
    } catch {
      return fallback;
    }
  },
  set(key, value) {
    try {
      window.localStorage.setItem(`medibook.siri.${key}`, JSON.stringify(value));
    } catch {
      /* ignore */
    }
  },
};

// ---------- tiny, safe markdown: **bold**, _italic_ / *italic*, "- " bullets, line breaks
function inline(text, keyBase) {
  const parts = text.split(/(\*\*[^*]+\*\*|_[^_]+_|\*[^*]+\*)/g).filter(Boolean);
  return parts.map((part, i) => {
    const key = `${keyBase}-${i}`;
    if (part.startsWith("**") && part.endsWith("**")) return <strong key={key}>{part.slice(2, -2)}</strong>;
    if ((part.startsWith("_") && part.endsWith("_")) || (part.startsWith("*") && part.endsWith("*"))) return <em key={key}>{part.slice(1, -1)}</em>;
    return <span key={key}>{part}</span>;
  });
}
function RichText({ text }) {
  return text.split(/\n{2,}/).map((block, b) => {
    const lines = block.split("\n");
    const bullets = lines.filter((l) => l.trim().startsWith("- "));
    const others = lines.filter((l) => !l.trim().startsWith("- "));
    return (
      <div key={b} className="sr-block">
        {others.map((l, i) => (
          <p key={i}>{inline(l, `${b}-${i}`)}</p>
        ))}
        {bullets.length > 0 && (
          <ul>
            {bullets.map((l, i) => (
              <li key={i}>{inline(l.trim().slice(2), `${b}-b${i}`)}</li>
            ))}
          </ul>
        )}
      </div>
    );
  });
}

function readFile(file, as) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result);
    reader.onerror = () => reject(reader.error);
    if (as === "text") reader.readAsText(file);
    else reader.readAsDataURL(file);
  });
}

// Shrink big phone photos before sending (keeps text readable, saves bandwidth)
async function compressImage(dataUrl, maxSide = 1600) {
  const img = await new Promise((resolve, reject) => {
    const i = new Image();
    i.onload = () => resolve(i);
    i.onerror = reject;
    i.src = dataUrl;
  });
  const scale = Math.min(1, maxSide / Math.max(img.width, img.height));
  if (scale === 1 && dataUrl.length < 2_000_000) return dataUrl;
  const canvas = document.createElement("canvas");
  canvas.width = Math.round(img.width * scale);
  canvas.height = Math.round(img.height * scale);
  canvas.getContext("2d").drawImage(img, 0, 0, canvas.width, canvas.height);
  return canvas.toDataURL("image/jpeg", 0.85);
}

const timeAgo = (ts, t) => {
  const d = new Date(ts);
  const today = new Date();
  return d.toDateString() === today.toDateString()
    ? `${t.today}, ${d.toLocaleTimeString("en-IN", { hour: "numeric", minute: "2-digit" })}`
    : d.toLocaleDateString("en-IN", { day: "numeric", month: "short" });
};

// ---------- cards
function DoctorMini({ d, onNavigate, t }) {
  return (
    <div className="sr-card">
      <div className="sr-card-top">
        <span className="avatar avatar-xs">{initials(d.name)}</span>
        <div className="sr-card-text">
          <strong>{d.name}</strong>
          <span>{d.specialty} · {d.experience_years} yrs</span>
          <span>{d.hospital}, {d.city}</span>
        </div>
      </div>
      <div className="sr-card-foot">
        <span className="small">
          {d.review_count > 0 && <span className="rating"><Icon name="star" size={11} /> {d.rating}</span>} ₹{d.fee}
        </span>
        <Link to={`/doctors/${d.id}`} className="btn btn-primary btn-xs" onClick={onNavigate}>{t.book}</Link>
      </div>
    </div>
  );
}

function MedicineMini({ m, onAdd, canAdd, t }) {
  const [state, setState] = useState("idle");
  const add = async () => {
    setState("busy");
    const ok = await onAdd([{ medicine_id: m.id, quantity: 1 }]);
    setState(ok ? "done" : "idle");
  };
  return (
    <div className="sr-card">
      <div className="sr-card-top">
        <span className="sr-med-icon">{m.icon}</span>
        <div className="sr-card-text">
          <strong>{m.name}</strong>
          <span>{m.pack_size}</span>
        </div>
      </div>
      <div className="sr-card-foot">
        <span className="small"><strong>{formatINR(m.price)}</strong> {Number(m.mrp) > Number(m.price) && <span className="mrp">{formatINR(m.mrp)}</span>}</span>
        {canAdd ? (
          <button className={`btn btn-xs ${state === "done" ? "btn-success" : "btn-soft"}`} onClick={add} disabled={state !== "idle" || !m.in_stock}>
            {!m.in_stock ? t.outOfStock : state === "done" ? <><Icon name="check" size={13} /> {t.added}</> : state === "busy" ? "…" : <><Icon name="plus" size={13} /> {t.add}</>}
          </button>
        ) : (
          <Link to="/login" className="btn btn-xs btn-outline">{t.login}</Link>
        )}
      </div>
    </div>
  );
}

function PrescriptionPanel({ rx, onAdd, canAdd, t }) {
  const [rows, setRows] = useState(() => rx.matches.map((m) => ({ ...m, selected: m.in_stock })));
  const [state, setState] = useState("idle");
  const chosen = rows.filter((r) => r.selected);
  const total = chosen.reduce((sum, r) => sum + Number(r.price) * r.quantity, 0);
  const update = (id, patch) => setRows((list) => list.map((r) => (r.medicine_id === id ? { ...r, ...patch } : r)));

  const addAll = async () => {
    setState("busy");
    const ok = await onAdd(chosen.map((r) => ({ medicine_id: r.medicine_id, quantity: r.quantity })));
    setState(ok ? "done" : "idle");
  };

  return (
    <div className="sr-rx">
      <div className="sr-rx-head"><Icon name="file" size={15} /> {t.fromRx}</div>
      {rows.map((r) => (
        <label key={r.medicine_id} className={`sr-rx-row ${r.selected ? "on" : ""} ${!r.in_stock ? "disabled" : ""}`}>
          <input type="checkbox" checked={r.selected} disabled={!r.in_stock || state === "done"} onChange={(e) => update(r.medicine_id, { selected: e.target.checked })} />
          <span className="sr-rx-name">
            <strong>{r.name}</strong>
            <span>
              {r.pack_size} · {formatINR(r.price)}
              {r.requires_prescription && <span className="rx-dot">Rx</span>}
              {!r.in_stock && <span className="text-red"> · {t.outOfStock}</span>}
            </span>
            <span className="sr-rx-src">“{r.matched_text}”</span>
          </span>
          <span className="sr-qty" onClick={(e) => e.preventDefault()}>
            <button type="button" aria-label="−" onClick={() => update(r.medicine_id, { quantity: Math.max(1, r.quantity - 1) })} disabled={state === "done"}>−</button>
            <span>{r.quantity}</span>
            <button type="button" aria-label="+" onClick={() => update(r.medicine_id, { quantity: Math.min(10, r.quantity + 1) })} disabled={state === "done"}>+</button>
          </span>
        </label>
      ))}
      {canAdd ? (
        <button className={`btn btn-block btn-sm ${state === "done" ? "btn-success" : "btn-primary"}`} onClick={addAll} disabled={!chosen.length || state !== "idle"}>
          {state === "done" ? <><Icon name="check" size={15} /> {t.addedToCart}</> : state === "busy" ? t.adding : t.addToCart(chosen.length, formatINR(total))}
        </button>
      ) : (
        <Link to="/login" className="btn btn-block btn-sm btn-outline">{t.loginToAdd}</Link>
      )}
      {state === "done" && <Link to="/cart" className="sr-link-inline">{t.goToCart}</Link>}
    </div>
  );
}

// ---------- main widget
export default function SiriWidget() {
  const { user } = useAuth();
  const { refreshCart } = useCart();
  const toast = useToast();
  const navigate = useNavigate();
  const userKey = user?.id || "guest";

  const [open, setOpen] = useState(false);
  const [view, setView] = useState("chat"); // chat | history
  const [config, setConfig] = useState({ mode: "basic", i18n: {} });
  const [lang, setLang] = useState(() => pref.get("lang", "auto"));
  const [speakerOn, setSpeakerOn] = useState(() => pref.get("speaker", false));
  const [chatId, setChatId] = useState(newChatId);
  const [messages, setMessages] = useState([]);
  const [chats, setChats] = useState(() => loadChats(userKey));
  const [input, setInput] = useState("");
  const [attachment, setAttachment] = useState(null); // {name, kind: image|text, data}
  const [busy, setBusy] = useState(false);
  const [status, setStatus] = useState("");
  const [listening, setListening] = useState(false);
  const [speakingIdx, setSpeakingIdx] = useState(null);
  const [seen, setSeen] = useState(false);
  const [langOpen, setLangOpen] = useState(false);

  const listRef = useRef(null);
  const fileRef = useRef(null);
  const inputRef = useRef(null);
  const stopListenRef = useRef(null);
  const fromVoiceRef = useRef(false);
  const warnedVoiceRef = useRef({});

  const uiLang = lang === "auto" ? "en" : lang;
  const t = siriText(uiLang);
  const isPatient = user?.role === "patient";
  const hidden = user && !isPatient; // staff dashboards don't need the patient assistant

  // ---- setup
  useEffect(() => {
    api.get("/assistant/config/").then((r) => setConfig(r.data)).catch(() => {});
  }, []);

  // switching account -> separate chat history
  useEffect(() => {
    setChats(loadChats(userKey));
    setMessages([]);
    setChatId(newChatId());
  }, [userKey]);

  const greetingMessage = useCallback(
    (forLang = uiLang) => {
      const tt = siriText(forLang);
      return {
        role: "assistant",
        lang: forLang,
        reply: tt.greeting(NAME, user?.first_name),
        quick_replies: config.i18n?.[forLang]?.quick_replies || config.quick_replies || [],
      };
    },
    [uiLang, user, config]
  );

  useEffect(() => {
    if (open && messages.length === 0) setMessages([greetingMessage()]);
    if (open) {
      setSeen(true);
      setTimeout(() => inputRef.current?.focus(), 50);
    } else {
      stopSpeaking();
      stopListenRef.current?.();
      setSpeakingIdx(null);
    }
  }, [open]); // eslint-disable-line react-hooks/exhaustive-deps

  // save the conversation after every change
  useEffect(() => {
    if (messages.some((m) => m.role === "user")) setChats(saveChat(userKey, chatId, messages));
  }, [messages, chatId, userKey]);

  // New user message / typing -> scroll to bottom; new reply -> show the START of the reply
  useEffect(() => {
    const list = listRef.current;
    if (!list || view !== "chat") return;
    const lastEl = list.querySelector(".sr-msg:last-of-type");
    if (!busy && messages[messages.length - 1]?.role === "assistant" && lastEl && messages.length > 1) {
      list.scrollTo({ top: lastEl.offsetTop - 12, behavior: "smooth" });
    } else {
      list.scrollTo({ top: list.scrollHeight, behavior: "smooth" });
    }
  }, [messages, busy, view]);

  useEffect(() => {
    const onKey = (e) => e.key === "Escape" && setOpen(false);
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  if (hidden) return null;

  // ---- language & speaker
  const chooseLang = (code) => {
    setLang(code);
    pref.set("lang", code);
    setLangOpen(false);
    // refresh the greeting if the chat hasn't started yet
    if (!messages.some((m) => m.role === "user")) setMessages([greetingMessage(code === "auto" ? "en" : code)]);
  };

  const toggleSpeaker = () => {
    const next = !speakerOn;
    setSpeakerOn(next);
    pref.set("speaker", next);
    if (!next) {
      stopSpeaking();
      setSpeakingIdx(null);
    }
    toast(next ? t.speakerOn : t.speakerOff);
  };

  const readAloud = (msg, idx) => {
    if (speakingIdx === idx) {
      stopSpeaking();
      setSpeakingIdx(null);
      return;
    }
    const msgLang = msg.lang || uiLang;
    const ok = speak(msg.reply, msgLang, () => setSpeakingIdx((cur) => (cur === idx ? null : cur)));
    if (ok) setSpeakingIdx(idx);
    else if (!warnedVoiceRef.current[msgLang]) {
      warnedVoiceRef.current[msgLang] = true;
      toast(t.noVoice(t.langName[msgLang] || msgLang), "error");
    }
  };

  // ---- chats
  const startNewChat = () => {
    stopSpeaking();
    stopListenRef.current?.();
    setSpeakingIdx(null);
    setChatId(newChatId());
    setMessages([greetingMessage()]);
    setAttachment(null);
    setInput("");
    setView("chat");
    setTimeout(() => inputRef.current?.focus(), 50);
  };

  const openChat = (chat) => {
    stopSpeaking();
    setSpeakingIdx(null);
    setChatId(chat.id);
    setMessages(chat.messages);
    setView("chat");
  };

  const removeChat = (chat) => {
    const list = deleteChat(userKey, chat.id);
    setChats(list);
    if (chat.id === chatId) startNewChat();
  };

  // ---- cart
  const addToCart = async (items) => {
    if (!isPatient) {
      navigate("/login");
      return false;
    }
    try {
      const { data } = await api.post("/cart/bulk/", { items });
      refreshCart();
      if (data.added.length) toast(`${data.added.length} × ${t.addedToCart}`);
      if (data.skipped.length) toast(data.skipped.join(", "), "error");
      return data.added.length > 0;
    } catch (err) {
      toast(errorMessage(err), "error");
      return false;
    }
  };

  // ---- attachments
  const onPickFile = async (e) => {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file) return;
    if (file.size > MAX_FILE_MB * 1024 * 1024) {
      toast(t.fileTooBig(MAX_FILE_MB), "error");
      return;
    }
    try {
      if (file.type.startsWith("image/")) {
        const data = await compressImage(await readFile(file, "dataurl"));
        setAttachment({ name: file.name, kind: "image", data });
      } else {
        setAttachment({ name: file.name, kind: "text", data: (await readFile(file, "text")).slice(0, 8000) });
      }
    } catch {
      toast(t.readFail, "error");
    }
  };

  // Basic mode: read the photo in the browser with OCR (tesseract.js). Hindi/Telugu prescriptions are
  // usually written with English medicine names, so English OCR is used.
  const ocr = async (dataUrl) => {
    setStatus(t.reading);
    const { default: Tesseract } = await import("tesseract.js");
    const result = await Tesseract.recognize(dataUrl, "eng", {
      logger: (m) => m.status === "recognizing text" && setStatus(`${t.reading} ${Math.round(m.progress * 100)}%`),
    });
    return result.data.text;
  };

  // ---- send
  const send = async (text, opts = {}) => {
    const message = (text ?? input).trim();
    const att = opts.skipAttachment ? null : attachment;
    if (!message && !att && !opts.use_last_prescription) return;
    stopSpeaking();
    setSpeakingIdx(null);

    const userMsg = {
      role: "user",
      text: message || (att ? "📎" : ""),
      voice: !!opts.voice,
      attachment: att ? { name: att.name, kind: att.kind, preview: att.kind === "image" ? att.data : null } : null,
    };
    const history = messages
      .slice(-10)
      .map((m) => ({ role: m.role, content: m.role === "user" ? m.text : m.reply }))
      .filter((m) => m.content);
    setMessages((list) => [...list, userMsg]);
    setInput("");
    setAttachment(null);
    setBusy(true);
    setStatus("");

    try {
      const payload = { message, history, lang, use_last_prescription: !!opts.use_last_prescription };
      if (att?.kind === "text") payload.attachment_text = att.data;
      if (att?.kind === "image") {
        if (config.mode === "ai") payload.image = att.data;
        else {
          try {
            payload.attachment_text = await ocr(att.data);
          } catch {
            throw new Error(t.readFail);
          }
        }
      }
      setStatus("");
      const { data } = await api.post("/assistant/chat/", payload);
      let idx = 0;
      setMessages((list) => {
        idx = list.length;
        return [...list, { role: "assistant", ...data }];
      });
      // Read the answer aloud if the patient spoke, or if the speaker is on
      if (opts.voice || speakerOn) {
        setTimeout(() => {
          const replyLang = data.lang || uiLang;
          const ok = speak(data.reply, replyLang, () => setSpeakingIdx((cur) => (cur === idx ? null : cur)));
          if (ok) setSpeakingIdx(idx);
          else if (!warnedVoiceRef.current[replyLang]) {
            warnedVoiceRef.current[replyLang] = true;
            toast(t.noVoice(t.langName[replyLang] || replyLang), "error");
          }
        }, 120);
      }
    } catch (err) {
      const msg = err.response ? errorMessage(err) : err.message || errorMessage(err);
      setMessages((list) => [...list, { role: "assistant", lang: uiLang, reply: msg, error: true }]);
    } finally {
      setBusy(false);
      setStatus("");
    }
  };

  const onQuick = (q) => {
    if (LAST_RX.test(q)) send(q, { use_last_prescription: true, skipAttachment: true });
    else send(q);
  };

  // ---- voice input
  const toggleMic = () => {
    if (listening) {
      stopListenRef.current?.();
      return;
    }
    if (!canListen) {
      toast(t.micUnsupported, "error");
      return;
    }
    stopSpeaking();
    setSpeakingIdx(null);
    setListening(true);
    fromVoiceRef.current = true;
    stopListenRef.current = listen(lang === "auto" ? "en" : lang, {
      onText: (spoken, isFinal) => {
        setInput(spoken);
        if (isFinal && spoken) send(spoken, { voice: true });
      },
      onEnd: () => setListening(false),
      onError: (code) => {
        setListening(false);
        const inFrame = window.self !== window.top;
        const msg = code === "not-allowed" ? (inFrame ? t.micPreview : t.micBlocked) : code === "no-speech" ? t.micNoSpeech : code === "network" ? t.micNetwork : t.micUnsupported;
        toast(msg, "error");
      },
    });
  };

  const closeOnMobile = () => {
    if (window.matchMedia("(max-width: 760px)").matches) setOpen(false);
  };

  const last = messages[messages.length - 1];
  const currentLang = LANGS.find((l) => l.code === lang) || LANGS[0];

  return (
    <>
      <button
        type="button"
        className={`siri-fab ${open ? "open" : ""}`}
        onClick={() => setOpen((o) => !o)}
        aria-label={open ? `Close ${NAME}` : t.ask(NAME)}
        aria-expanded={open}
      >
        {open ? <Icon name="x" size={26} stroke={2.4} /> : <Icon name="sparkle" size={28} stroke={1.8} />}
        {!open && !seen && <span className="siri-ping" />}
        {!open && <span className="siri-fab-label">{t.ask(NAME)}</span>}
      </button>

      {open && (
        <section className="siri-panel" role="dialog" aria-label={`${NAME} assistant`}>
          <header className="siri-head">
            <span className="siri-avatar"><Icon name="sparkle" size={20} /></span>
            <div className="siri-title">
              <strong>{NAME}</strong>
              <span>
                <span className={`siri-online ${listening ? "rec" : ""}`} /> {listening ? t.listening : config.mode === "ai" ? `${t.subtitle} · AI` : t.subtitle}
              </span>
            </div>
            <div className="siri-tools">
              <div className="siri-lang">
                <button className="siri-tool lang-btn" onClick={() => setLangOpen((o) => !o)} aria-haspopup="menu" aria-expanded={langOpen} title={t.language}>
                  <Icon name="globe" size={16} /> {currentLang.short}
                </button>
                {langOpen && (
                  <div className="siri-lang-menu" role="menu">
                    {LANGS.map((l) => (
                      <button key={l.code} role="menuitemradio" aria-checked={lang === l.code} className={lang === l.code ? "on" : ""} onClick={() => chooseLang(l.code)}>
                        {l.label} {lang === l.code && <Icon name="check" size={14} />}
                      </button>
                    ))}
                  </div>
                )}
              </div>
              {canSpeak && (
                <button className={`siri-tool ${speakerOn ? "on" : ""}`} onClick={toggleSpeaker} aria-pressed={speakerOn} title={speakerOn ? t.speakerOn : t.speakerOff}>
                  <Icon name={speakerOn ? "volume" : "volumeOff"} size={18} />
                </button>
              )}
              <button className={`siri-tool ${view === "history" ? "on" : ""}`} onClick={() => setView(view === "history" ? "chat" : "history")} title={t.recent} aria-label={t.recent}>
                <Icon name="history" size={18} />
              </button>
              <button className="siri-tool" onClick={startNewChat} title={t.newChat} aria-label={t.newChat}>
                <Icon name="newChat" size={18} />
              </button>
              <button className="siri-tool" onClick={() => setOpen(false)} aria-label="Close">
                <Icon name="x" size={18} />
              </button>
            </div>
          </header>
          <div className="siri-disclaimer">
            <Icon name="info" size={13} /> {config.i18n?.[uiLang]?.disclaimer || config.disclaimer || "General guidance only, not a diagnosis. Emergency? Call 112."}
          </div>

          {view === "history" ? (
            <div className="siri-history">
              <button className="btn btn-primary btn-block btn-sm" onClick={startNewChat}>
                <Icon name="newChat" size={16} /> {t.newChat}
              </button>
              <div className="sh-title">{t.recent}</div>
              {chats.length === 0 ? (
                <p className="muted small center">{t.noChats}</p>
              ) : (
                <ul className="sh-list">
                  {chats.map((c) => (
                    <li key={c.id} className={c.id === chatId ? "current" : ""}>
                      <button className="sh-open" onClick={() => openChat(c)}>
                        <Icon name="message" size={16} />
                        <span className="sh-text">
                          <strong>{c.title || "…"}</strong>
                          <span>{timeAgo(c.updated, t)} · {c.count}</span>
                        </span>
                      </button>
                      <button className="sh-delete" onClick={() => removeChat(c)} aria-label={t.deleteChat} title={t.deleteChat}>
                        <Icon name="trash" size={16} />
                      </button>
                    </li>
                  ))}
                </ul>
              )}
              <button className="btn btn-ghost btn-block btn-sm" onClick={() => setView("chat")}>
                <Icon name="arrowLeft" size={16} /> {t.back}
              </button>
            </div>
          ) : (
            <>
              <div className="siri-messages" ref={listRef} onClick={() => setLangOpen(false)}>
                {messages.map((m, i) =>
                  m.role === "user" ? (
                    <div key={i} className="sr-msg user">
                      {m.attachment?.preview && <img src={m.attachment.preview} alt="" className="sr-attach-img" />}
                      {m.attachment && !m.attachment.preview && <div className="sr-attach-file"><Icon name="file" size={14} /> {m.attachment.name}</div>}
                      {m.text && m.text !== "📎" && (
                        <div className="sr-bubble">
                          {m.voice && <Icon name="mic" size={13} className="sr-voice-tag" />} {m.text}
                        </div>
                      )}
                    </div>
                  ) : (
                    <div key={i} className={`sr-msg bot ${m.urgent ? "urgent" : ""} ${m.error ? "error" : ""}`}>
                      <div className="sr-bubble">
                        <RichText text={m.reply || ""} />
                        {canSpeak && m.reply && (
                          <button className={`sr-listen ${speakingIdx === i ? "on" : ""}`} onClick={() => readAloud(m, i)} title={speakingIdx === i ? t.stop : t.listen}>
                            <Icon name={speakingIdx === i ? "stopCircle" : "volume"} size={14} /> {speakingIdx === i ? t.stop : t.listen}
                            {!voiceFor(m.lang || uiLang) && m.lang && m.lang !== "en" && <span className="sr-novoice">!</span>}
                          </button>
                        )}
                      </div>
                      {m.cards?.length > 0 && (
                        <div className="sr-cards">
                          {m.cards.map((c) =>
                            c.type === "doctor" ? (
                              <DoctorMini key={`d${c.id}`} d={c} onNavigate={closeOnMobile} t={t} />
                            ) : (
                              <MedicineMini key={`m${c.id}`} m={c} onAdd={addToCart} canAdd={isPatient} t={t} />
                            )
                          )}
                        </div>
                      )}
                      {m.prescription?.matches?.length > 0 && <PrescriptionPanel rx={m.prescription} onAdd={addToCart} canAdd={isPatient} t={t} />}
                      {m.links?.length > 0 && (
                        <div className="sr-links">
                          {m.links.map((l) => (
                            <Link key={l.to + l.label} to={l.to} className="sr-link" onClick={closeOnMobile}>
                              {l.label} <Icon name="chevronRight" size={14} />
                            </Link>
                          ))}
                        </div>
                      )}
                    </div>
                  )
                )}
                {busy && (
                  <div className="sr-msg bot sr-typing-row">
                    <div className="sr-bubble typing">
                      {status ? <span className="small">{status}</span> : <><span /><span /><span /></>}
                    </div>
                  </div>
                )}
                {!busy && last?.role === "assistant" && last.quick_replies?.length > 0 && (
                  <div className="sr-quick">
                    {last.quick_replies.map((q) => (
                      <button key={q} onClick={() => onQuick(q)}>{q}</button>
                    ))}
                  </div>
                )}
              </div>

              <form
                className={`siri-input ${listening ? "listening" : ""}`}
                onSubmit={(e) => {
                  e.preventDefault();
                  send();
                }}
              >
                {attachment && (
                  <div className="sr-attach-chip">
                    {attachment.kind === "image" ? <img src={attachment.data} alt="" /> : <Icon name="file" size={16} />}
                    <span>{attachment.name}</span>
                    <button type="button" onClick={() => setAttachment(null)} aria-label="Remove"><Icon name="x" size={14} /></button>
                  </div>
                )}
                <div className="siri-input-row">
                  <button type="button" className="siri-icon-btn" onClick={() => fileRef.current?.click()} aria-label={t.attach} title={t.attach}>
                    <Icon name="clip" size={20} />
                  </button>
                  <input ref={fileRef} type="file" accept="image/*,.txt,text/plain" hidden onChange={onPickFile} />
                  <textarea
                    ref={inputRef}
                    rows={1}
                    value={input}
                    onChange={(e) => setInput(e.target.value)}
                    onKeyDown={(e) => {
                      if (e.key === "Enter" && !e.shiftKey) {
                        e.preventDefault();
                        send();
                      }
                    }}
                    placeholder={listening ? t.listening : attachment ? t.notePlaceholder : t.placeholder(NAME)}
                    aria-label={t.placeholder(NAME)}
                    maxLength={2000}
                    lang={uiLang}
                  />
                  {input.trim() || attachment ? (
                    <button className="siri-send" disabled={busy} aria-label="Send">
                      <Icon name="send" size={18} />
                    </button>
                  ) : (
                    <button
                      type="button"
                      className={`siri-mic ${listening ? "on" : ""} ${!canListen ? "off" : ""}`}
                      onClick={toggleMic}
                      disabled={busy}
                      aria-pressed={listening}
                      aria-label={listening ? t.micStop : t.micStart}
                      title={!canListen ? t.micUnsupported : listening ? t.micStop : t.micStart}
                    >
                      <Icon name={listening ? "stopCircle" : "mic"} size={20} />
                    </button>
                  )}
                </div>
              </form>
            </>
          )}
        </section>
      )}
    </>
  );
}
