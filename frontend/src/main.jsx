import React, { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  FileText,
  Plus,
  MessageSquare,
  PanelLeft,
  ArrowUp,
  UploadCloud,
  ShieldCheck,
  Sparkles,
  BookOpen,
  Trash2,
  ChevronRight,
  LoaderCircle,
  CheckCircle2,
  Info,
  FileSearch,
} from "lucide-react";
import "./style.css";
import Auth from "./Auth";
import { api } from "./api";
function App() {
  const [docs, setDocs] = useState([]),
    [selected, setSelected] = useState(null),
    [messages, setMessages] = useState([]),
    [status, setStatus] = useState(null),
    [q, setQ] = useState(""),
    [busy, setBusy] = useState(false),
    [uploading, setUploading] = useState(false),
    [error, setError] = useState(""),
    [sidebar, setSidebar] = useState(false),
    [drag, setDrag] = useState(false);
  const input = useRef(null),
    bottom = useRef(null);
  async function refresh() {
    let d = await api("/api/documents");
    setDocs(d.documents);
    return d.documents;
  }
  useEffect(() => {
    api("/api/status")
      .then(async (s) => {
        setStatus(s);
        if (s.user) await refresh();
      })
      .catch(() => setError("Cannot connect to the Django API."));
  }, []);
  useEffect(() => {
    if (selected) {
      api(`/api/documents/${selected.id}`)
        .then((d) => setMessages(d.messages))
        .catch((e) => setError(e.message));
    } else setMessages([]);
  }, [selected?.id]);
  useEffect(() => {
    bottom.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, busy]);
  async function upload(file) {
    if (!file) return;
    setError("");
    setUploading(true);
    try {
      let form = new FormData();
      form.append("file", file);
      let d = await api("/api/documents", { method: "POST", body: form });
      await refresh();
      setSelected(d);
      setSidebar(false);
    } catch (e) {
      setError(e.message);
    } finally {
      setUploading(false);
      if (input.current) input.current.value = "";
    }
  }
  async function remove(e, d) {
    e.stopPropagation();
    if (!window.confirm(`Delete ${d.name} and its chat history?`)) return;
    try {
      await api(`/api/documents/${d.id}`, { method: "DELETE" });
      if (selected?.id === d.id) setSelected(null);
      await refresh();
    } catch (e) {
      setError(e.message);
    }
  }
  async function ask(e, example) {
    e?.preventDefault();
    let value = (example || q).trim();
    if (!value || !selected || busy) return;
    setError("");
    setQ("");
    setBusy(true);
    try {
      let m = await api(`/api/documents/${selected.id}/ask`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: value }),
      });
      setMessages((prev) => [...prev, m]);
    } catch (e) {
      setQ(value);
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }
  async function signedIn(d) {
    let st = await api("/api/status");
    setStatus(st);
    await refresh();
    setError("");
  }
  async function signOut() {
    try {
      await api("/api/logout", { method: "POST" });
      const st = await api("/api/status");
      setStatus(st);
      setDocs([]);
      setSelected(null);
      setMessages([]);
    } catch (e) {
      setError(e.message);
    }
  }
  const drop = (e) => {
    e.preventDefault();
    setDrag(false);
    upload(e.dataTransfer.files[0]);
  };
  if (!status)
    return (
      <div className="authshell">
        <div className="authcard">{error || "Connecting to DocAssist…"}</div>
      </div>
    );
  if (!status.user) return <Auth onSuccess={signedIn} />;
  return (
    <div className="shell">
      <aside className={sidebar ? "sidebar open" : "sidebar"}>
        <div className="brand">
          <div className="brandmark">
            <FileSearch size={19} />
          </div>
          <div>
            <strong>
              docassist<span>.</span>
            </strong>
            <small>YOUR DOCUMENT WORKSPACE</small>
          </div>
          <button
            className="iconbtn close"
            onClick={() => setSidebar(false)}
            aria-label="Close sidebar"
          >
            ×
          </button>
        </div>
        <button
          className="newdoc"
          onClick={() => input.current?.click()}
          disabled={uploading}
        >
          <Plus size={16} />
          {uploading ? "Uploading…" : "Add a document"}
        </button>
        <div className="sidebarlabel">
          YOUR LIBRARY <span>{String(docs.length).padStart(2, "0")}</span>
        </div>
        <div className="doclist">
          {docs.length === 0 ? (
            <p className="sideempty">Your documents will appear here.</p>
          ) : (
            docs.map((d) => (
              <div
                key={d.id}
                className={"docitem " + (selected?.id === d.id ? "active" : "")}
                onClick={() => {
                  setSelected(d);
                  setSidebar(false);
                }}
                role="button"
                tabIndex="0"
                onKeyDown={(e) => {
                  if (e.key === "Enter") {
                    setSelected(d);
                    setSidebar(false);
                  }
                }}
              >
                <FileText size={16} />
                <span title={d.name}>{d.name}</span>
                <button
                  className="delete"
                  aria-label={"Delete " + d.name}
                  onClick={(e) => remove(e, d)}
                >
                  <Trash2 size={14} />
                </button>
              </div>
            ))
          )}
        </div>
        <div className="sidebarbottom">
          <div className="privacy">
            <ShieldCheck size={17} />
            <div>
              <strong>Built with care</strong>
              <p>
                Documents stay in this app’s database. When AI is enabled,
                relevant passages are sent to the model provider.
              </p>
            </div>
          </div>
          <div className="account">
            <span>{status.user}</span>
            <button onClick={signOut}>Sign out</button>
          </div>
          <div className="sidefoot">
            DOCASSIST <span>© 2026</span>
          </div>
        </div>
      </aside>
      <main>
        <header>
          <div className="headerleft">
            <button
              className="iconbtn mobile"
              onClick={() => setSidebar(true)}
              aria-label="Open sidebar"
            >
              <PanelLeft size={19} />
            </button>
            <span>Workspace</span>
            <ChevronRight size={15} />
            <b>{selected ? selected.name : "Overview"}</b>
          </div>
          <div className={"mode " + (status?.llm_configured ? "ready" : "")}>
            <span />{" "}
            {status?.llm_configured ? "AI ANSWERS ENABLED" : "RETRIEVAL MODE"}
          </div>
        </header>
        <input
          ref={input}
          type="file"
          accept=".pdf,.txt,application/pdf,text/plain"
          hidden
          onChange={(e) => upload(e.target.files[0])}
        />
        {error && (
          <div className="error" role="alert">
            <Info size={16} />
            {error}
            <button onClick={() => setError("")}>×</button>
          </div>
        )}
        {!selected ? (
          <div className="welcome">
            <div className="kicker">
              <span /> YOUR DOCUMENT INTELLIGENCE TOOL
            </div>
            <h1>
              Your documents,
              <br />
              <em>in conversation.</em>
            </h1>
            <p className="intro">
              Find the answers buried in your documents. Upload a file, ask a
              question, and get straight to the information that matters.
            </p>
            <div
              className={"dropzone " + (drag ? "drag" : "")}
              onDragOver={(e) => {
                e.preventDefault();
                setDrag(true);
              }}
              onDragLeave={() => setDrag(false)}
              onDrop={drop}
            >
              <div className="uploadicon">
                <UploadCloud size={25} />
              </div>
              <h2>
                {uploading ? "Reading your document…" : "Start with a document"}
              </h2>
              <p>
                Drag and drop your file here, or choose one from your device.
              </p>
              <button
                className="primary"
                onClick={() => input.current?.click()}
                disabled={uploading}
              >
                {uploading ? (
                  <LoaderCircle className="spin" size={16} />
                ) : (
                  <Plus size={16} />
                )}{" "}
                Choose a file
              </button>
              <div className="formats">
                <span>PDF</span>
                <span>TXT</span>
                <i /> Up to 4 MB
              </div>
            </div>
            <div className="how">
              <div className="howtitle">
                A SIMPLER WAY TO FIND ANSWERS <span>01 — 03</span>
              </div>
              <div className="steps">
                <div>
                  <span>01</span>
                  <strong>Upload</strong>
                  <p>Add a text-based PDF or TXT file to your workspace.</p>
                </div>
                <div>
                  <span>02</span>
                  <strong>Ask</strong>
                  <p>Type a question about the content of your document.</p>
                </div>
                <div>
                  <span>03</span>
                  <strong>Explore</strong>
                  <p>Review relevant passages and verify your sources.</p>
                </div>
              </div>
            </div>
          </div>
        ) : (
          <div className="workspace">
            <div className="dochead">
              <div className="fileicon">
                <FileText size={22} />
              </div>
              <div>
                <div className="kicker">CURRENT DOCUMENT</div>
                <h1>{selected.name}</h1>
                <p>
                  <CheckCircle2 size={13} /> Ready to search <span>•</span>{" "}
                  {selected.chunks} passages indexed
                </p>
              </div>
              <button
                className="addsmall"
                onClick={() => input.current?.click()}
              >
                <Plus size={15} /> Add document
              </button>
            </div>
            <div className="conversation">
              <div className="conversationhead">
                <div>
                  <span className="kicker">DOCUMENT CHAT</span>
                  <h2>
                    Ask away<span>.</span>
                  </h2>
                </div>
                <div className="powered">
                  <Sparkles size={15} />{" "}
                  {status?.llm_configured
                    ? "LLM + RETRIEVAL"
                    : "PASSAGE RETRIEVAL"}
                </div>
              </div>
              {!status?.llm_configured && (
                <div className="modeinfo">
                  <Info size={16} />
                  <span>
                    <b>Retrieval mode:</b> Relevant passages will be shown.
                    Configure an OpenAI API key to generate answers.
                  </span>
                </div>
              )}
              {messages.length === 0 && !busy ? (
                <div className="chatempty">
                  <div className="chatemptyicon">
                    <MessageSquare size={24} />
                  </div>
                  <h3>What would you like to know?</h3>
                  <p>
                    Ask a specific question to find the most relevant
                    information in this document.
                  </p>
                  <div className="suggestions">
                    {[
                      "What are the main topics?",
                      "What are the key requirements?",
                      "Summarize the important details",
                    ].map((s) => (
                      <button key={s} onClick={(e) => ask(e, s)}>
                        {s} <ArrowUp size={14} />
                      </button>
                    ))}
                  </div>
                </div>
              ) : (
                <div className="chatlist">
                  {messages.map((m) => (
                    <div key={m.id} className="exchange">
                      <div className="userrow">
                        <div className="userbubble">{m.question}</div>
                        <div className="useravatar">YOU</div>
                      </div>
                      <div className="answerrow">
                        <div className="botavatar">
                          <Sparkles size={15} />
                        </div>
                        <div className="answerbody">
                          <div className="answerlabel">
                            DOCASSIST{" "}
                            <span>
                              {m.mode === "generated"
                                ? "AI ANSWER"
                                : "PASSAGE SEARCH"}
                            </span>
                          </div>
                          <div className="answertext">{m.answer}</div>
                          {m.sources?.length > 0 && (
                            <div className="sources">
                              <div className="sourcetitle">
                                <BookOpen size={14} /> SOURCE PASSAGES{" "}
                                <span>
                                  {String(m.sources.length).padStart(2, "0")}
                                </span>
                              </div>
                              {m.sources.map((s) => (
                                <details key={s.index}>
                                  <summary>
                                    <span className="sourcenum">
                                      {String(s.index).padStart(2, "0")}
                                    </span>
                                    <span>
                                      {selected.name}{" "}
                                      {s.page
                                        ? `· Page ${s.page}`
                                        : "· Text passage"}
                                    </span>
                                    <ChevronRight size={15} />
                                  </summary>
                                  <p>{s.excerpt}</p>
                                </details>
                              ))}
                            </div>
                          )}
                        </div>
                      </div>
                    </div>
                  ))}
                  {busy && (
                    <div className="loading">
                      <LoaderCircle className="spin" size={16} /> Searching your
                      document…
                    </div>
                  )}
                  <div ref={bottom} />
                </div>
              )}
            </div>
            <div className="composer">
              <form onSubmit={ask}>
                <input
                  value={q}
                  onChange={(e) => setQ(e.target.value)}
                  placeholder="Ask a question about your document..."
                  maxLength="1000"
                  aria-label="Ask a question"
                />
                <button disabled={!q.trim() || busy} aria-label="Send question">
                  <ArrowUp size={19} />
                </button>
              </form>
              <p>
                Answers can be inaccurate. Always check the source passages. Do
                not upload sensitive documents to this demo.
              </p>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
createRoot(document.getElementById("root")).render(<App />);
