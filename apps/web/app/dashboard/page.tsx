"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { createBrowserClient } from "@supabase/ssr";

const supabase = createBrowserClient(
  process.env.NEXT_PUBLIC_SUPABASE_URL!,
  process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!,
);

type Device = {
  id: string;
  name: string;
  asset_type: string;
  hostname: string | null;
  ip_address: string | null;
  location: string | null;
  monitoring_status: "unknown" | "online" | "offline";
  archived_at: string | null;
};

type Member = {
  id: string;
  user_id: string;
  email: string;
  role: "owner" | "admin" | "operator" | "viewer";
  active: boolean;
};

type DashboardSummary = {
  total_devices: number;
  online_devices: number;
  offline_devices: number;
  unknown_devices: number;
  active_alerts: number;
  open_tickets: number;
};

type Alert = {
  id: string;
  title: string;
  severity: "info" | "warning" | "critical";
  status: "open" | "acknowledged" | "resolved";
};

type Ticket = {
  id: string;
  title: string;
  category: string;
  priority: "low" | "medium" | "high" | "critical";
  status: "open" | "assigned" | "in_progress" | "resolved" | "closed";
  assignee_id: string | null;
};

export default function DashboardPage() {
  const router = useRouter();
  const [message, setMessage] = useState("Loading organisation context...");
  const [organisationId, setOrganisationId] = useState("");
  const [accessToken, setAccessToken] = useState("");
  const [userId, setUserId] = useState("");
  const [organisationName, setOrganisationName] = useState("");
  const [timezone, setTimezone] = useState("UTC");
  const [role, setRole] = useState("");
  const [devices, setDevices] = useState<Device[]>([]);
  const [members, setMembers] = useState<Member[]>([]);
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [tickets, setTickets] = useState<Ticket[]>([]);
  const [search, setSearch] = useState("");
  const [showArchived, setShowArchived] = useState(false);
  const [deviceForm, setDeviceForm] = useState({
    name: "",
    asset_type: "",
    hostname: "",
    ip_address: "",
    location: "",
  });
  const [memberForm, setMemberForm] = useState({
    user_id: "",
    role: "viewer",
  });
  const [ticketForm, setTicketForm] = useState({
    title: "",
    category: "General",
    priority: "medium",
    device_id: "",
  });
  const [refreshNonce, setRefreshNonce] = useState(0);

  useEffect(() => {
    supabase.auth.getSession().then(async ({ data }) => {
      if (!data.session) {
        setMessage("Session required");
        router.push("/signin");
        return;
      }

      setAccessToken(data.session.access_token);
      const meResponse = await fetch(
        `${process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000"}/api/me`,
        { headers: { Authorization: `Bearer ${data.session.access_token}` } },
      );
      if (meResponse.ok) {
        const me = await meResponse.json();
        setUserId(me.user_id);
      }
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
      setRole(membership.role);
      setMessage(`${organisation.name} - ${membership.role}`);
    });
  }, [router]);

  const apiBase = process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000";
  const canMutate = role === "owner" || role === "admin";

  useEffect(() => {
    if (!organisationId || !accessToken) return;

    async function loadOrganisationData() {
      const headers = { Authorization: `Bearer ${accessToken}` };
      const deviceParams = new URLSearchParams({
        include_archived: String(showArchived),
      });
      if (search.trim()) deviceParams.set("search", search.trim());

      const [settingsResponse, devicesResponse, membersResponse, summaryResponse, alertsResponse, ticketsResponse] = await Promise.all([
        fetch(`${apiBase}/api/organisations/${organisationId}/settings`, { headers }),
        fetch(`${apiBase}/api/organisations/${organisationId}/devices?${deviceParams}`, { headers }),
        fetch(`${apiBase}/api/organisations/${organisationId}/members`, { headers }),
        fetch(`${apiBase}/api/organisations/${organisationId}/dashboard`, { headers }),
        fetch(`${apiBase}/api/organisations/${organisationId}/alerts`, { headers }),
        fetch(`${apiBase}/api/organisations/${organisationId}/tickets`, { headers }),
      ]);

      if (!settingsResponse.ok || !devicesResponse.ok || !membersResponse.ok ||
          !summaryResponse.ok || !alertsResponse.ok || !ticketsResponse.ok) {
        setMessage("Organisation data could not be loaded");
        return;
      }
      const settings = await settingsResponse.json();
      setTimezone(settings.timezone);
      setDevices(await devicesResponse.json());
      setMembers(await membersResponse.json());
      setSummary(await summaryResponse.json());
      setAlerts(await alertsResponse.json());
      setTickets(await ticketsResponse.json());
    }

    loadOrganisationData();
  }, [organisationId, accessToken, apiBase, search, showArchived, refreshNonce]);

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

  async function createDevice(event: React.FormEvent) {
    event.preventDefault();
    const response = await fetch(
      `${apiBase}/api/organisations/${organisationId}/devices`,
      {
        method: "POST",
        headers: {
          Authorization: `Bearer ${accessToken}`,
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          ...deviceForm,
          hostname: deviceForm.hostname || null,
          ip_address: deviceForm.ip_address || null,
          location: deviceForm.location || null,
        }),
      },
    );
    if (!response.ok) {
      const body = await response.json();
      setMessage(body.detail ?? "Device could not be created");
      return;
    }
    setDeviceForm({ name: "", asset_type: "", hostname: "", ip_address: "", location: "" });
    setMessage("Device created");
    setRefreshNonce((current) => current + 1);
  }

  async function archiveDevice(deviceId: string) {
    const response = await fetch(
      `${apiBase}/api/organisations/${organisationId}/devices/${deviceId}/archive`,
      { method: "POST", headers: { Authorization: `Bearer ${accessToken}` } },
    );
    setMessage(response.ok ? "Device archived" : "Device could not be archived");
    if (response.ok) setRefreshNonce((current) => current + 1);
  }

  async function addMember(event: React.FormEvent) {
    event.preventDefault();
    const response = await fetch(
      `${apiBase}/api/organisations/${organisationId}/members`,
      {
        method: "POST",
        headers: {
          Authorization: `Bearer ${accessToken}`,
          "Content-Type": "application/json",
        },
        body: JSON.stringify(memberForm),
      },
    );
    if (!response.ok) {
      const body = await response.json();
      setMessage(body.detail ?? "Member could not be added");
      return;
    }
    setMemberForm({ user_id: "", role: "viewer" });
    setMessage("Member added");
    setRefreshNonce((current) => current + 1);
  }

  async function changeMemberRole(memberId: string, nextRole: string) {
    const response = await fetch(
      `${apiBase}/api/organisations/${organisationId}/members/${memberId}`,
      {
        method: "PATCH",
        headers: {
          Authorization: `Bearer ${accessToken}`,
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ role: nextRole }),
      },
    );
    setMessage(response.ok ? "Member role updated" : "Member role could not be changed");
    if (response.ok) setRefreshNonce((current) => current + 1);
  }

  async function deactivateMember(memberId: string) {
    const response = await fetch(
      `${apiBase}/api/organisations/${organisationId}/members/${memberId}/deactivate`,
      { method: "POST", headers: { Authorization: `Bearer ${accessToken}` } },
    );
    setMessage(response.ok ? "Member deactivated" : "Member could not be deactivated");
    if (response.ok) setRefreshNonce((current) => current + 1);
  }

  async function saveSettings(event: React.FormEvent) {
    event.preventDefault();
    const response = await fetch(
      `${apiBase}/api/organisations/${organisationId}/settings`,
      {
        method: "PATCH",
        headers: {
          Authorization: `Bearer ${accessToken}`,
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ timezone }),
      },
    );
    setMessage(response.ok ? "Organisation settings saved" : "Settings could not be saved");
    if (response.ok) setRefreshNonce((current) => current + 1);
  }

  async function transitionAlert(alertId: string, action: "acknowledge" | "resolve") {
    const response = await fetch(
      `${apiBase}/api/organisations/${organisationId}/alerts/${alertId}/${action}`,
      {
        method: "POST",
        headers: { Authorization: `Bearer ${accessToken}`, "Content-Type": "application/json" },
        body: "{}",
      },
    );
    setMessage(response.ok ? `Alert ${action}d` : `Alert could not be ${action}d`);
    if (response.ok) setRefreshNonce((current) => current + 1);
  }

  async function createTicket(event: React.FormEvent) {
    event.preventDefault();
    const response = await fetch(
      `${apiBase}/api/organisations/${organisationId}/tickets`,
      {
        method: "POST",
        headers: { Authorization: `Bearer ${accessToken}`, "Content-Type": "application/json" },
        body: JSON.stringify({
          title: ticketForm.title,
          category: ticketForm.category,
          priority: ticketForm.priority,
          device_id: ticketForm.device_id || null,
        }),
      },
    );
    if (!response.ok) {
      const body = await response.json();
      setMessage(body.detail ?? "Ticket could not be created");
      return;
    }
    setTicketForm({ title: "", category: "General", priority: "medium", device_id: "" });
    setMessage("Ticket created");
    setRefreshNonce((current) => current + 1);
  }

  async function updateTicket(ticketId: string, payload: { assignee_id?: string; status?: Ticket["status"] }) {
    const response = await fetch(
      `${apiBase}/api/organisations/${organisationId}/tickets/${ticketId}`,
      {
        method: "PATCH",
        headers: { Authorization: `Bearer ${accessToken}`, "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      },
    );
    if (!response.ok) {
      const body = await response.json();
      setMessage(body.detail ?? "Ticket could not be updated");
      return;
    }
    setMessage("Ticket updated");
    setRefreshNonce((current) => current + 1);
  }

  return (
    <main className="dashboard-page">
      <header className="dashboard-header">
        <div>
          <p className="eyebrow">ICT Guardian</p>
          <h1>{organisationName || "Organisation"} dashboard</h1>
          <p className="dashboard-status">{message}</p>
        </div>
        <button className="secondary-button" type="button" onClick={signOut}>Sign out</button>
      </header>

      {organisationId && (
        <>
          {canMutate && (
            <section>
              <h2>Organisation settings</h2>
              <form onSubmit={saveSettings}>
                <label htmlFor="timezone">Timezone</label>
                <input id="timezone" value={timezone} onChange={(event) => setTimezone(event.target.value)} />
                <button type="submit">Save</button>
              </form>
            </section>
          )}

          {summary && (
            <section>
              <h2>Organisation overview</h2>
              <p>
                Total devices: {summary.total_devices} | Online: {summary.online_devices} |
                Offline: {summary.offline_devices} | Unknown: {summary.unknown_devices} |
                Active alerts: {summary.active_alerts} | Open tickets: {summary.open_tickets}
              </p>
            </section>
          )}

          <section>
            <h2>Alerts</h2>
            {alerts.length === 0 ? (
              <p>No alerts.</p>
            ) : (
              alerts.map((alert) => (
                <p key={alert.id}>
                  {alert.title} - {alert.severity} - {alert.status}
                  {canMutate && alert.status === "open" && (
                    <button type="button" onClick={() => transitionAlert(alert.id, "acknowledge")}>Acknowledge</button>
                  )}
                  {canMutate && alert.status !== "resolved" && (
                    <button type="button" onClick={() => transitionAlert(alert.id, "resolve")}>Resolve</button>
                  )}
                </p>
              ))
            )}
          </section>

          <section>
            <h2>Tickets</h2>
            <form onSubmit={createTicket}>
              <input required placeholder="Ticket title" value={ticketForm.title}
                onChange={(event) => setTicketForm({ ...ticketForm, title: event.target.value })} />
              <input required placeholder="Category" value={ticketForm.category}
                onChange={(event) => setTicketForm({ ...ticketForm, category: event.target.value })} />
              <select value={ticketForm.priority}
                onChange={(event) => setTicketForm({ ...ticketForm, priority: event.target.value })}>
                <option value="low">Low</option>
                <option value="medium">Medium</option>
                <option value="high">High</option>
                <option value="critical">Critical</option>
              </select>
              <button type="submit">Create ticket</button>
            </form>
            {tickets.length === 0 ? (
              <p>No tickets.</p>
            ) : (
              tickets.map((ticket) => (
                <p key={ticket.id}>
                  {ticket.title} - {ticket.category} - {ticket.priority} - {ticket.status}
                  {canMutate && (
                    <>
                      {" "}
                      <select
                        aria-label={`Assignee for ${ticket.title}`}
                        value={ticket.assignee_id ?? ""}
                        onChange={(event) => updateTicket(ticket.id, {
                          assignee_id: event.target.value || undefined,
                        })}
                      >
                        <option value="">Unassigned</option>
                        {members
                          .filter((member) => member.active && member.role !== "viewer")
                          .map((member) => (
                            <option key={member.id} value={member.user_id}>
                              {member.email || member.user_id}
                            </option>
                          ))}
                      </select>
                    </>
                  )}
                  {(canMutate || ticket.assignee_id === userId) && (
                    <>
                      {" "}
                      <select
                        aria-label={`Status for ${ticket.title}`}
                        value={ticket.status}
                        onChange={(event) => updateTicket(ticket.id, {
                          status: event.target.value as Ticket["status"],
                        })}
                      >
                        <option value="open">Open</option>
                        <option value="assigned">Assigned</option>
                        <option value="in_progress">In progress</option>
                        <option value="resolved">Resolved</option>
                        <option value="closed">Closed</option>
                      </select>
                    </>
                  )}
                </p>
              ))
            )}
          </section>

          <section>
            <h2>Devices</h2>
            <label htmlFor="device-search">Search</label>
            <input id="device-search" value={search} onChange={(event) => setSearch(event.target.value)} />
            <label>
              <input type="checkbox" checked={showArchived} onChange={(event) => setShowArchived(event.target.checked)} />
              {" "}Show archived
            </label>

            {canMutate && (
              <form onSubmit={createDevice}>
                <input required placeholder="Device name" value={deviceForm.name} onChange={(event) => setDeviceForm({ ...deviceForm, name: event.target.value })} />
                <input required placeholder="Asset type" value={deviceForm.asset_type} onChange={(event) => setDeviceForm({ ...deviceForm, asset_type: event.target.value })} />
                <input placeholder="Hostname" value={deviceForm.hostname} onChange={(event) => setDeviceForm({ ...deviceForm, hostname: event.target.value })} />
                <input placeholder="IP address" value={deviceForm.ip_address} onChange={(event) => setDeviceForm({ ...deviceForm, ip_address: event.target.value })} />
                <input placeholder="Location" value={deviceForm.location} onChange={(event) => setDeviceForm({ ...deviceForm, location: event.target.value })} />
                <button type="submit">Create device</button>
              </form>
            )}

            {devices.length === 0 ? (
              <p>No devices found.</p>
            ) : (
              <table>
                <thead><tr><th>Name</th><th>Type</th><th>Status</th><th>Location</th><th>State</th></tr></thead>
                <tbody>
                  {devices.map((device) => (
                    <tr key={device.id}>
                      <td>{device.name}</td>
                      <td>{device.asset_type}</td>
                      <td>{device.monitoring_status}</td>
                      <td>{device.location ?? "-"}</td>
                      <td>
                        {device.archived_at
                          ? "Archived"
                          : canMutate
                            ? <button type="button" onClick={() => archiveDevice(device.id)}>Archive</button>
                            : "Active"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </section>

          {canMutate && (
            <section>
              <h2>Members</h2>
              <form onSubmit={addMember}>
                <input required placeholder="Existing auth user UUID" value={memberForm.user_id} onChange={(event) => setMemberForm({ ...memberForm, user_id: event.target.value })} />
                <select value={memberForm.role} onChange={(event) => setMemberForm({ ...memberForm, role: event.target.value })}>
                  {role === "owner" && <option value="owner">Owner</option>}
                  <option value="admin">Admin</option>
                  <option value="operator">Technician</option>
                  <option value="viewer">Viewer</option>
                </select>
                <button type="submit">Add existing member</button>
              </form>
              {members.map((member) => (
                <p key={member.id}>
                  {member.email || member.user_id} - {member.role} - {member.active ? "Active" : "Inactive"}
                  {member.active && member.role !== "owner" && (
                    <>
                      {" "}
                      <select
                        aria-label={`Role for ${member.email || member.user_id}`}
                        value={member.role}
                        onChange={(event) => changeMemberRole(member.id, event.target.value)}
                      >
                        <option value="admin">Admin</option>
                        <option value="operator">Technician</option>
                        <option value="viewer">Viewer</option>
                      </select>
                      {" "}
                      <button type="button" onClick={() => deactivateMember(member.id)}>Deactivate</button>
                    </>
                  )}
                </p>
              ))}
            </section>
          )}
        </>
      )}
    </main>
  );
}
