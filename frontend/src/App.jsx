import { useMemo, useState } from "react";

const todayString = () => new Date().toISOString().slice(0, 10);

const Section = ({ title, subtitle, children }) => (
  <section className="panel">
    <header>
      <h2>{title}</h2>
      {subtitle && <p>{subtitle}</p>}
    </header>
    {children}
  </section>
);

export default function App() {
  const initialBaseUrl =
    import.meta.env.VITE_API_URL?.replace(/\/$/, "") || "http://localhost:8000";
  const [apiUrl, setApiUrl] = useState(initialBaseUrl);
  const baseUrl = useMemo(() => apiUrl.replace(/\/$/, ""), [apiUrl]);

  const [username, setUsername] = useState("demo_player");
  const [password, setPassword] = useState("password123");
  const [token, setToken] = useState("");
  const [currentUser, setCurrentUser] = useState("");

  const [gameId, setGameId] = useState("puzzle");
  const [score, setScore] = useState(150);
  const [limit, setLimit] = useState(10);

  const [leaderboard, setLeaderboard] = useState([]);
  const [rankInfo, setRankInfo] = useState(null);
  const [reportStart, setReportStart] = useState(todayString());
  const [reportEnd, setReportEnd] = useState(todayString());
  const [reportLimit, setReportLimit] = useState(5);
  const [reportEntries, setReportEntries] = useState([]);

  const [status, setStatus] = useState("");
  const [busy, setBusy] = useState(false);

  const request = async (path, { method = "GET", auth = false, body } = {}) => {
    setBusy(true);
    const headers = { "Content-Type": "application/json" };
    if (auth && token) {
      headers.Authorization = `Bearer ${token}`;
    }
    try {
      const res = await fetch(`${baseUrl}${path}`, {
        method,
        headers,
        body: body ? JSON.stringify(body) : undefined,
      });
      if (!res.ok) {
        const detail = await res.json().catch(() => ({}));
        throw new Error(detail.detail || detail.message || `Request failed (${res.status})`);
      }
      if (res.status === 204) return null;
      return await res.json();
    } finally {
      setBusy(false);
    }
  };

  const handleRegister = async () => {
    try {
      const data = await request("/register", {
        method: "POST",
        body: { username, password },
      });
      setToken(data.access_token);
      setCurrentUser(username);
      setStatus("Registered and authenticated.");
    } catch (err) {
      setStatus(err.message);
    }
  };

  const handleLogin = async () => {
    try {
      const data = await request("/login", {
        method: "POST",
        body: { username, password },
      });
      setToken(data.access_token);
      setCurrentUser(username);
      setStatus("Logged in.");
    } catch (err) {
      setStatus(err.message);
    }
  };

  const handleSubmitScore = async () => {
    if (!token) {
      setStatus("Login first to submit scores.");
      return;
    }
    try {
      await request("/score", {
        method: "POST",
        auth: true,
        body: { game_id: gameId, score: Number(score) },
      });
      setStatus("Score submitted.");
      fetchLeaderboard();
      fetchRank();
    } catch (err) {
      setStatus(err.message);
    }
  };

  const fetchLeaderboard = async () => {
    try {
      const data = await request(`/leaderboard/${gameId}/top?limit=${limit}`);
      setLeaderboard(data.entries || []);
      setStatus("Leaderboard refreshed.");
    } catch (err) {
      setStatus(err.message);
    }
  };

  const fetchRank = async () => {
    if (!token) {
      setStatus("Login to view your rank.");
      return;
    }
    try {
      const data = await request(`/leaderboard/${gameId}/rank`, { auth: true });
      setRankInfo(data);
      setStatus("Rank fetched.");
    } catch (err) {
      setRankInfo(null);
      setStatus(err.message);
    }
  };

  const fetchReport = async () => {
    try {
      const data = await request(`/reports/${gameId}/top`, {
        method: "POST",
        body: {
          start: reportStart,
          end: reportEnd,
          limit: Number(reportLimit),
        },
      });
      setReportEntries(data.entries || []);
      setStatus("Report ready.");
    } catch (err) {
      setStatus(err.message);
    }
  };

  return (
    <div className="app-shell">
      <header className="hero">
        <div>
          <p className="eyebrow">Redis + FastAPI + React</p>
          <h1>Real-Time Leaderboard Console</h1>
          <p>Register players, push scores, and inspect live rankings backed by Redis sorted sets.</p>
        </div>
        <div className="status-block">
          <label htmlFor="api-url">API Base URL</label>
          <input
            id="api-url"
            value={apiUrl}
            onChange={(e) => setApiUrl(e.target.value)}
            placeholder="http://localhost:8000"
          />
          <span className="status-text">{busy ? "Working..." : status}</span>
        </div>
      </header>

      <main className="grid">
        <Section title="1. Authenticate" subtitle="Create a user or sign back in to get a JWT.">
          <div className="form-row">
            <label>Username</label>
            <input value={username} onChange={(e) => setUsername(e.target.value)} />
          </div>
          <div className="form-row">
            <label>Password</label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
          </div>
          <div className="button-row">
            <button onClick={handleRegister}>Register + Token</button>
            <button onClick={handleLogin} className="secondary">
              Login
            </button>
          </div>
          {currentUser && (
            <p className="hint">Authenticated as {currentUser}</p>
          )}
        </Section>

        <Section title="2. Submit Scores" subtitle="Increment Redis sorted sets in real time.">
          <div className="form-row">
            <label>Game ID</label>
            <input value={gameId} onChange={(e) => setGameId(e.target.value)} />
          </div>
          <div className="form-row">
            <label>Score Delta</label>
            <input
              type="number"
              value={score}
              onChange={(e) => setScore(e.target.value)}
            />
          </div>
          <button onClick={handleSubmitScore}>Submit Score</button>
          <p className="hint">Requires a token. Each submit bumps both global and daily boards.</p>
        </Section>

        <Section title="3. Leaderboard" subtitle="Pull the latest top players for any game.">
          <div className="form-row">
            <label>Max rows</label>
            <input
              type="number"
              min="1"
              max="100"
              value={limit}
              onChange={(e) => setLimit(e.target.value)}
            />
          </div>
          <div className="button-row">
            <button onClick={fetchLeaderboard}>Refresh Top</button>
            <button onClick={fetchRank} className="secondary">
              Fetch My Rank
            </button>
          </div>
          <div className="table-wrapper">
            <table>
              <thead>
                <tr>
                  <th>#</th>
                  <th>Player</th>
                  <th>Score</th>
                </tr>
              </thead>
              <tbody>
                {leaderboard.length === 0 && (
                  <tr>
                    <td colSpan={3} className="empty">
                      No scores yet. Submit one!
                    </td>
                  </tr>
                )}
                {leaderboard.map((entry) => (
                  <tr key={entry.username}>
                    <td>{entry.rank}</td>
                    <td>{entry.username}</td>
                    <td>{entry.score.toLocaleString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {rankInfo && (
            <div className="badge">
              Your rank: #{rankInfo.rank} — {rankInfo.score.toLocaleString()} pts
            </div>
          )}
        </Section>

        <Section title="4. Reports" subtitle="Union daily leaderboards within a time window.">
          <div className="form-grid">
            <div>
              <label>Start</label>
              <input type="date" value={reportStart} onChange={(e) => setReportStart(e.target.value)} />
            </div>
            <div>
              <label>End</label>
              <input type="date" value={reportEnd} onChange={(e) => setReportEnd(e.target.value)} />
            </div>
            <div>
              <label>Limit</label>
              <input
                type="number"
                min="1"
                max="100"
                value={reportLimit}
                onChange={(e) => setReportLimit(e.target.value)}
              />
            </div>
          </div>
          <button onClick={fetchReport}>Generate Report</button>
          <ul className="report-list">
            {reportEntries.length === 0 && <li className="empty">No data for this window.</li>}
            {reportEntries.map((entry) => (
              <li key={`${entry.username}-${entry.rank}`}>
                <span>
                  <strong>#{entry.rank}</strong> {entry.username}
                </span>
                <span>{entry.score.toLocaleString()} pts</span>
              </li>
            ))}
          </ul>
        </Section>
      </main>
    </div>
  );
}
