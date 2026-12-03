"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { createBrowserClient } from "@supabase/ssr";

const supabase = createBrowserClient(
  process.env.NEXT_PUBLIC_SUPABASE_URL!,
  process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!,
);

export default function SignInPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(false);

  async function signIn(event: React.FormEvent) {
    event.preventDefault();
    setLoading(true);
    setMessage("");
    const { error } = await supabase.auth.signInWithPassword({ email, password });
    setLoading(false);
    if (error) {
      setMessage("Sign-in failed. Check the supplied credentials.");
      return;
    }
    router.push("/dashboard");
  }

  async function recover(event: React.FormEvent) {
    event.preventDefault();
    setLoading(true);
    await supabase.auth.resetPasswordForEmail(email);
    setLoading(false);
    setMessage("If an account exists for that address, recovery instructions have been sent.");
  }

  return (
    <main className="signin-page">
      <div className="signin-card">
        <div className="brand-mark" aria-hidden="true">IG</div>
        <p className="eyebrow">Secure operations portal</p>
        <h1>ICT Guardian</h1>
        <p className="signin-subtitle">Sign in to manage devices, alerts and support tickets.</p>
        <form className="signin-form" onSubmit={signIn}>
          <div className="field">
            <label htmlFor="email">Email</label>
            <input id="email" type="email" required autoComplete="email" value={email} onChange={(event) => setEmail(event.target.value)} />
          </div>
          <div className="field">
            <label htmlFor="password">Password</label>
            <input id="password" type="password" required autoComplete="current-password" value={password} onChange={(event) => setPassword(event.target.value)} />
          </div>
          <button className="primary-button" type="submit" disabled={loading}>{loading ? "Signing in..." : "Sign in"}</button>
        </form>
        <button className="text-button" type="button" disabled={loading || !email} onClick={recover}>Reset password</button>
        {message && <p className="form-message" role="status">{message}</p>}
      </div>
    </main>
  );
}
