"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { createBrowserClient } from "@supabase/ssr";

const supabase = createBrowserClient(
  process.env.NEXT_PUBLIC_SUPABASE_URL!,
  process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!,
);

export default function DashboardPage() {
  const router = useRouter();
  const [message, setMessage] = useState("Loading organisation context...");
  const [organisationId, setOrganisationId] = useState("");
  const [accessToken, setAccessToken] = useState("");
  const [organisationName, setOrganisationName] = useState("");

  useEffect(() => {
    supabase.auth.getSession().then(async ({ data }) => {
      if (!data.session) {
        setMessage("Session required");
        router.push("/signin");
        return;
      }

      setAccessToken(data.session.access_token);
      const { data: memberships, error } = await supabase
        .from("memberships")
        .select("organisation_id, role, organisations(name)")
        .eq("active", true);

      if (error || !memberships?.length) {
        setMessage("No active organisation membership");
        return;
      }

      const membership = memberships[0] as {
        organisation_id: string;
        role: string;
        organisations: { name: string } | { name: string }[];
      };
      const organisation = Array.isArray(membership.organisations)
        ? membership.organisations[0]
        : membership.organisations;
      if (!organisation) {
        setMessage("Organisation context unavailable");
        return;
      }
      setOrganisationId(membership.organisation_id);
      setOrganisationName(organisation.name);
      setMessage(`${organisation.name} - ${membership.role}`);
    });
  }, [router]);

  async function signOut() {
    if (organisationId && accessToken) {
      await fetch(
        `${process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000"}/api/organisations/${organisationId}/audit/sign_out`,
        { method: "POST", headers: { Authorization: `Bearer ${accessToken}` } },
      );
    }
    await supabase.auth.signOut();
    router.push("/signin");
  }

  async function openOrganisation() {
    if (!organisationId || !accessToken) return;
    const response = await fetch(
      `${process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000"}/api/organisations/${organisationId}`,
      { headers: { Authorization: `Bearer ${accessToken}` } },
    );
    if (!response.ok) {
      setMessage("Organisation access denied");
      return;
    }
    const organisation = await response.json();
    setOrganisationName(organisation.name);
    setMessage(`${organisation.name} - ${organisation.role}`);
  }

  return (
    <main style={{ maxWidth: 720, margin: "80px auto", padding: 24 }}>
      <h1>Organisation dashboard</h1>
      <p>{message}</p>
      {organisationId && (
        <button type="button" onClick={openOrganisation}>
          Open {organisationName || "organisation"}
        </button>
      )}
      {" "}
      <button type="button" onClick={signOut}>Sign out</button>
    </main>
  );
}
