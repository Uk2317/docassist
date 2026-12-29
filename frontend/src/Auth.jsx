import React, { useState } from "react";
import { FileSearch, ArrowUp, ShieldCheck } from "lucide-react";
import { api } from "./api";

export default function Auth({ onSuccess, loading }) {
  const [register, setRegister] = useState(false),
    [username, setUsername] = useState(""),
    [password, setPassword] = useState(""),
    [err, setErr] = useState(""),
    [busy, setBusy] = useState(false);
  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setErr("");
    try {
      let d = await api(register ? "/api/register" : "/api/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username, password }),
      });
      setPassword("");
      await onSuccess(d);
    } catch (e) {
      setErr(e.message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="authshell">
      <div className="authbrand">
        <div className="brandmark">
          <FileSearch size={19} />
        </div>
        <strong>
          docassist<span>.</span>
        </strong>
      </div>
      <div className="authcard">
        <div className="kicker">A PRIVATE DOCUMENT WORKSPACE</div>
        <h1>{register ? "Create your account." : "Welcome back."}</h1>
        <p>
          {register
            ? "Create an account to keep your documents and chats together."
            : "Sign in to continue to your documents."}
        </p>
        {err && (
          <div className="autherror" role="alert">
            {err}
          </div>
        )}
        <form onSubmit={submit}>
          <label>
            USERNAME
            <input
              required
              minLength="3"
              maxLength="150"
              autoComplete="username"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
            />
          </label>
          <label>
            PASSWORD
            <input
              required
              minLength="10"
              maxLength="128"
              type="password"
              autoComplete={register ? "new-password" : "current-password"}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
          </label>
          <button disabled={busy || loading} className="authsubmit">
            {busy ? "Please wait…" : register ? "Create account" : "Sign in"}{" "}
            <ArrowUp size={17} />
          </button>
        </form>
        <p className="authswitch">
          {register ? "Already have an account?" : "New to DocAssist?"}{" "}
          <button
            onClick={() => {
              setRegister(!register);
              setErr("");
            }}
          >
            {register ? "Sign in" : "Create an account"}
          </button>
        </p>
      </div>
      <p className="authnote">
        <ShieldCheck size={14} /> Your account keeps your documents separate
        from other users.
      </p>
    </div>
  );
}
