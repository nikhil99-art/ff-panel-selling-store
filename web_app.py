#!/usr/bin/env python3
"""
Decoded Nikhil BR Rank Web Dashboard
Modern web interface for controlling BR Matchmaking and Account Management.
Compatible with Railway, Docker, VPS, and local execution.
"""
import asyncio
import os
import sys
import json
import hmac
import hashlib
import signal
from pathlib import Path
from aiohttp import web

ROOT = Path(__file__).resolve().parent
ACCS_FILE = ROOT / "accs.txt"

# State management
current_process = None
log_subscribers = set()
recent_logs = []
MAX_RECENT_LOGS = 200

def broadcast_log(line: str):
    recent_logs.append(line)
    if len(recent_logs) > MAX_RECENT_LOGS:
        recent_logs.pop(0)
    for queue in list(log_subscribers):
        try:
            queue.put_nowait(line)
        except Exception:
            pass

async def read_stream(stream, prefix=""):
    while True:
        line = await stream.readline()
        if not line:
            break
        text = line.decode('utf-8', errors='replace').rstrip()
        broadcast_log(f"{prefix}{text}")

def load_saved_accounts():
    if not ACCS_FILE.exists():
        return []
    results = []
    with open(ACCS_FILE, "r", encoding="utf-8", errors="ignore") as f:
        for idx, line in enumerate(f, 1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split("|")
            uid = parts[0] if len(parts) > 0 else ""
            region = parts[2] if len(parts) > 2 and parts[2] else "IND"
            results.append({"index": idx, "raw": line, "uid": uid, "region": region})
    return results

# HTML Dashboard Page
HTML_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Decoded Nikhil - BR Rank Web Panel</title>
  <script src="https://cdn.tailwindcss.com"></script>
  <style>
    @import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600;700&family=Inter:wght@400;600;700&display=swap');
    body { font-family: 'Inter', sans-serif; background-color: #0b0f19; color: #f3f4f6; }
    .mono { font-family: 'JetBrains Mono', monospace; }
    .neon-border { border: 1px solid rgba(59, 130, 246, 0.4); box-shadow: 0 0 15px rgba(59, 130, 246, 0.15); }
    .terminal-scroll::-webkit-scrollbar { width: 6px; }
    .terminal-scroll::-webkit-scrollbar-thumb { background: #374151; border-radius: 4px; }
  </style>
</head>
<body class="min-h-screen p-4 sm:p-6 lg:p-8">
  <div class="max-w-6xl mx-auto space-y-6">
    
    <!-- Top Header -->
    <header class="flex flex-col sm:flex-row justify-between items-start sm:items-center bg-gray-900/90 backdrop-blur p-5 rounded-2xl neon-border">
      <div class="flex items-center space-x-3.5">
        <div class="w-12 h-12 flex-shrink-0 filter drop-shadow-[0_0_12px_rgba(56,189,248,0.5)] transition-transform hover:scale-105">
          <svg viewBox="0 0 120 120" fill="none" xmlns="http://www.w3.org/2000/svg" class="w-full h-full">
  <defs>
    <linearGradient id="shieldGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#00f2fe"/>
      <stop offset="50%" stop-color="#4facfe"/>
      <stop offset="100%" stop-color="#7f00ff"/>
    </linearGradient>
    <linearGradient id="coreGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#38bdf8"/>
      <stop offset="50%" stop-color="#818cf8"/>
      <stop offset="100%" stop-color="#c084fc"/>
    </linearGradient>
    <linearGradient id="darkBg" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#0f172a"/>
      <stop offset="100%" stop-color="#020617"/>
    </linearGradient>
    <filter id="neonGlow" x="-20%" y="-20%" width="140%" height="140%">
      <feDropShadow dx="0" dy="0" stdDeviation="4" flood-color="#38bdf8" flood-opacity="0.6"/>
    </filter>
  </defs>
  <!-- Outer Cyber Hex Shield -->
  <polygon points="60,6 110,30 110,78 60,114 10,78 10,30" fill="url(#darkBg)" stroke="url(#shieldGrad)" stroke-width="3" filter="url(#neonGlow)"/>
  <!-- Tech Circuit Accent Ring -->
  <polygon points="60,15 101,35 101,73 60,103 19,73 19,35" fill="none" stroke="#38bdf8" stroke-width="1.2" stroke-dasharray="8 4" opacity="0.45"/>
  <!-- Corner Tech Accents -->
  <line x1="60" y1="6" x2="60" y2="15" stroke="#38bdf8" stroke-width="2"/>
  <line x1="10" y1="30" x2="19" y2="35" stroke="#38bdf8" stroke-width="2"/>
  <line x1="110" y1="30" x2="101" y2="35" stroke="#38bdf8" stroke-width="2"/>
  <line x1="110" y1="78" x2="101" y2="73" stroke="#818cf8" stroke-width="2"/>
  <line x1="10" y1="78" x2="19" y2="73" stroke="#818cf8" stroke-width="2"/>
  <line x1="60" y1="114" x2="60" y2="103" stroke="#c084fc" stroke-width="2"/>
  <!-- Cyber Wings / Crossbars -->
  <path d="M28 42 L42 42 L48 50 L34 50 Z" fill="url(#coreGrad)" opacity="0.75"/>
  <path d="M92 42 L78 42 L72 50 L86 50 Z" fill="url(#coreGrad)" opacity="0.75"/>
  <path d="M25 54 L38 54 L44 60 L31 60 Z" fill="url(#coreGrad)" opacity="0.6"/>
  <path d="M95 54 L82 54 L76 60 L89 60 Z" fill="url(#coreGrad)" opacity="0.6"/>
  <path d="M30 64 L40 64 L44 68 L34 68 Z" fill="url(#coreGrad)" opacity="0.45"/>
  <path d="M90 64 L80 64 L76 68 L86 68 Z" fill="url(#coreGrad)" opacity="0.45"/>
  <!-- Center Aggressive Cyber Lightning / Crest -->
  <path d="M64 22 L40 56 L56 56 L50 94 L80 50 L62 50 Z" fill="url(#shieldGrad)" filter="url(#neonGlow)"/>
  <!-- Center Glowing Nodes -->
  <circle cx="60" cy="53" r="2.5" fill="#ffffff"/>
  <circle cx="60" cy="18" r="2" fill="#38bdf8"/>
  <circle cx="60" cy="98" r="2" fill="#c084fc"/>
</svg>
        </div>
        <div>
          <div class="flex items-center gap-2 flex-wrap">
            <h1 class="text-xl sm:text-2xl font-bold bg-gradient-to-r from-cyan-400 via-blue-400 to-indigo-400 bg-clip-text text-transparent">
              Decoded Nikhil
            </h1>
            <a href="https://t.me/Decoxed_nxkhil0" target="_blank" rel="noopener noreferrer" class="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-sky-500/10 hover:bg-sky-500/20 border border-sky-500/30 text-sky-400 text-[11px] font-semibold transition">
              <svg class="w-3.5 h-3.5 fill-current" viewBox="0 0 24 24"><path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm4.64 6.8c-.15 1.58-.8 5.42-1.13 7.19-.14.75-.42 1-.68 1.03-.58.05-1.02-.38-1.58-.75-.88-.58-1.38-.94-2.23-1.5-.99-.65-.35-1.01.22-1.59.15-.15 2.71-2.48 2.76-2.69a.2.2 0 00-.05-.18c-.06-.05-.14-.03-.21-.02-.09.02-1.49.95-4.22 2.79-.4.27-.76.41-1.08.4-.36-.01-1.04-.2-1.55-.37-.63-.2-1.12-.31-1.08-.66.02-.18.27-.36.75-.55 2.92-1.27 4.86-2.11 5.83-2.51 2.78-1.16 3.35-1.36 3.73-1.36.08 0 .27.02.39.12.1.08.13.19.14.27-.01.06.01.24 0 .38z"/></svg>
              <span>@Decoxed_nxkhil0</span>
            </a>
          </div>
          <p class="text-xs text-gray-400">BR Rank Squad Control Web Dashboard</p>
        </div>
      </div>
      <div class="mt-4 sm:mt-0 flex items-center space-x-2.5 flex-wrap gap-y-2">
        <a href="https://t.me/Decoxed_nxkhil0" target="_blank" rel="noopener noreferrer" class="px-3 py-1.5 rounded-lg bg-sky-500/10 hover:bg-sky-500/20 border border-sky-500/30 text-sky-400 text-xs font-semibold shadow transition flex items-center gap-1.5">
          <svg class="w-3.5 h-3.5 fill-current" viewBox="0 0 24 24"><path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm4.64 6.8c-.15 1.58-.8 5.42-1.13 7.19-.14.75-.42 1-.68 1.03-.58.05-1.02-.38-1.58-.75-.88-.58-1.38-.94-2.23-1.5-.99-.65-.35-1.01.22-1.59.15-.15 2.71-2.48 2.76-2.69a.2.2 0 00-.05-.18c-.06-.05-.14-.03-.21-.02-.09.02-1.49.95-4.22 2.79-.4.27-.76.41-1.08.4-.36-.01-1.04-.2-1.55-.37-.63-.2-1.12-.31-1.08-.66.02-.18.27-.36.75-.55 2.92-1.27 4.86-2.11 5.83-2.51 2.78-1.16 3.35-1.36 3.73-1.36.08 0 .27.02.39.12.1.08.13.19.14.27-.01.06.01.24 0 .38z"/></svg>
          <span>Telegram</span>
        </a>
        <div id="statusBadge" class="flex items-center space-x-2 px-3 py-1.5 rounded-full bg-emerald-500/10 border border-emerald-500/30 text-emerald-400 text-xs font-semibold">
          <span class="w-2 h-2 rounded-full bg-emerald-400 animate-pulse"></span>
          <span id="statusText">System Ready</span>
        </div>
        <button onclick="stopProcess()" id="stopBtn" class="hidden px-3 py-1.5 rounded-lg bg-red-600 hover:bg-red-700 text-white text-xs font-semibold shadow transition">
          ⏹ Stop Task
        </button>
        <a href="/logout" class="px-3 py-1.5 rounded-lg bg-gray-800 hover:bg-gray-700 text-gray-300 text-xs font-semibold shadow transition flex items-center gap-1">
          <span>🚪</span> Logout
        </a>
      </div>
    </header>

    <!-- Main Grid -->
    <div class="grid grid-cols-1 lg:grid-cols-3 gap-6">
      
      <!-- Action Controls (Left Column) -->
      <div class="space-y-6 lg:col-span-1">
        
        <!-- Start BR Matches Card -->
        <div class="bg-gray-900/80 p-5 rounded-2xl border border-gray-800 space-y-4">
          <div class="flex items-center justify-between">
            <h2 class="text-md font-bold text-gray-200 flex items-center gap-2">
              <span>🎯</span> Start BR Matches
            </h2>
            <span class="text-xs bg-blue-500/10 text-blue-400 px-2 py-0.5 rounded border border-blue-500/20">BR RANK</span>
          </div>
          <p class="text-xs text-gray-400">Runs parallel squad matches using accounts from accs.txt.</p>
          <div class="text-xs text-indigo-300 bg-indigo-950/40 border border-indigo-800/40 px-3 py-2 rounded-xl flex items-center justify-between">
            <span>Ready Squads:</span>
            <span id="readySquadsText" class="font-mono font-semibold text-cyan-300">0 Squads (0 bots)</span>
          </div>
          <div class="space-y-2">
            <label class="text-xs font-medium text-gray-300">Matches per Squad</label>
            <input type="number" id="matchRounds" value="5" min="1" max="1000" class="w-full bg-gray-950 border border-gray-700 rounded-xl px-3.5 py-2 text-sm text-gray-200 focus:outline-none focus:border-blue-500">
          </div>
          <button onclick="startMatches()" class="w-full bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-500 hover:to-indigo-500 text-white font-semibold py-2.5 rounded-xl shadow-lg shadow-blue-500/20 text-sm transition">
            🚀 Launch BR Matches
          </button>
        </div>

        <!-- Account Generator Card -->
        <div class="bg-gray-900/80 p-5 rounded-2xl border border-gray-800 space-y-4">
          <div class="flex items-center justify-between">
            <h2 class="text-md font-bold text-gray-200 flex items-center gap-2">
              <span>👤</span> Guest Generator
            </h2>
            <span class="text-xs bg-cyan-500/10 text-cyan-400 px-2 py-0.5 rounded border border-cyan-500/20">Fast Gen</span>
          </div>
          <div class="grid grid-cols-2 gap-3">
            <div class="space-y-1">
              <label class="text-xs font-medium text-gray-300">Count</label>
              <input type="number" id="genCount" value="4" min="1" max="20" class="w-full bg-gray-950 border border-gray-700 rounded-xl px-3 py-2 text-sm text-gray-200 focus:outline-none focus:border-cyan-500">
            </div>
            <div class="space-y-1">
              <label class="text-xs font-medium text-gray-300">Name</label>
              <input type="text" id="genName" value="Guest" class="w-full bg-gray-950 border border-gray-700 rounded-xl px-3 py-2 text-sm text-gray-200 focus:outline-none focus:border-cyan-500">
            </div>
          </div>
          <button onclick="generateAccounts()" class="w-full bg-gradient-to-r from-cyan-600 to-teal-600 hover:from-cyan-500 hover:to-teal-500 text-white font-semibold py-2.5 rounded-xl shadow-lg shadow-cyan-500/20 text-sm transition">
            ⚡ Generate Guest Accounts
          </button>
        </div>

        <!-- Quick Add Account -->
        <div class="bg-gray-900/80 p-5 rounded-2xl border border-gray-800 space-y-3">
          <h2 class="text-md font-bold text-gray-200 flex items-center gap-2">
            <span>➕</span> Add Account
          </h2>
          <input type="text" id="newAccountLine" placeholder="UID|PASSWORD||IND||||||4" class="w-full bg-gray-950 border border-gray-700 rounded-xl px-3 py-2 text-xs text-gray-200 focus:outline-none focus:border-indigo-500">
          <button onclick="addAccount()" class="w-full bg-gray-800 hover:bg-gray-700 text-gray-200 font-medium py-2 rounded-xl text-xs transition">
            Save to accs.txt
          </button>
        </div>

        <!-- Guild UID Card -->
        <div class="bg-gray-900/80 p-5 rounded-2xl border border-gray-800 space-y-3">
          <div class="flex items-center justify-between">
            <h2 class="text-md font-bold text-gray-200 flex items-center gap-2">
              <span>🛡️</span> Guild UID
            </h2>
            <span class="text-xs bg-purple-500/10 text-purple-400 px-2 py-0.5 rounded border border-purple-500/20">Manual</span>
          </div>
          <p class="text-xs text-gray-400">Save or copy target Guild UID for reference.</p>
          <div class="space-y-2">
            <input type="text" id="guildUidInput" placeholder="Enter Guild UID (e.g. 100023456)" class="w-full bg-gray-950 border border-gray-700 rounded-xl px-3.5 py-2 text-sm text-gray-200 focus:outline-none focus:border-purple-500">
          </div>
          <div class="flex space-x-2">
            <button onclick="copyGuildUid()" class="flex-1 bg-gradient-to-r from-purple-600 to-indigo-600 hover:from-purple-500 hover:to-indigo-500 text-white font-semibold py-2 rounded-xl text-xs shadow-lg shadow-purple-500/20 transition">
              📋 Copy UID
            </button>
            <button onclick="saveGuildUid()" class="px-3 bg-gray-800 hover:bg-gray-700 text-gray-200 font-medium py-2 rounded-xl text-xs transition">
              💾 Save
            </button>
          </div>
          <div id="guildStatus" class="text-[11px] text-gray-500 text-center"></div>
        </div>



      </div>

      <!-- Right Column: Live Terminal & Accounts -->
      <div class="space-y-6 lg:col-span-2">
        
        <!-- Live Terminal Window -->
        <div class="bg-gray-950 rounded-2xl border border-gray-800 shadow-2xl overflow-hidden flex flex-col h-[420px]">
          <div class="bg-gray-900 px-4 py-2.5 border-b border-gray-800 flex items-center justify-between">
            <div class="flex items-center space-x-2">
              <span class="w-3 h-3 rounded-full bg-red-500/80"></span>
              <span class="w-3 h-3 rounded-full bg-yellow-500/80"></span>
              <span class="w-3 h-3 rounded-full bg-emerald-500/80"></span>
              <span class="text-xs text-gray-400 font-mono ml-2">live-console.log</span>
            </div>
            <button onclick="clearConsole()" class="text-xs text-gray-400 hover:text-gray-200 transition">
              Clear Logs
            </button>
          </div>
          <div id="consoleOutput" class="flex-1 p-4 overflow-y-auto terminal-scroll mono text-xs leading-relaxed space-y-1 text-emerald-400 bg-gray-950 select-text">
            <div class="text-gray-500">--- Live Terminal Output Ready ---</div>
          </div>
        </div>

        <!-- Saved Accounts List -->
        <div class="bg-gray-900/80 p-5 rounded-2xl border border-gray-800 space-y-3">
          <div class="flex justify-between items-center">
            <h2 class="text-md font-bold text-gray-200 flex items-center gap-2">
              <span>📋</span> Saved Accounts (<span id="accCount">0</span>)
              <span id="squadBadge" class="text-xs bg-indigo-500/20 text-indigo-300 border border-indigo-500/30 px-2 py-0.5 rounded-full font-normal">0 Squads</span>
            </h2>
            <button onclick="fetchAccounts()" class="text-xs text-cyan-400 hover:underline">
              Refresh
            </button>
          </div>
          <div id="accountsTable" class="max-h-48 overflow-y-auto terminal-scroll divide-y divide-gray-800 text-xs">
            <p class="text-gray-500 py-3 text-center">Loading accounts...</p>
          </div>
        </div>

      </div>
    </div>
  </div>

  <script>
    const consoleBox = document.getElementById('consoleOutput');
    const statusText = document.getElementById('statusText');
    const statusBadge = document.getElementById('statusBadge');
    const stopBtn = document.getElementById('stopBtn');

    function appendLog(line) {
      const el = document.createElement('div');
      el.textContent = line;
      consoleBox.appendChild(el);
      consoleBox.scrollTop = consoleBox.scrollHeight;
    }

    function clearConsole() {
      consoleBox.innerHTML = '<div class="text-gray-500">--- Console cleared ---</div>';
    }

    // Connect to Server-Sent Events (SSE)
    function connectSSE() {
      const source = new EventSource('/api/logs/stream');
      source.onmessage = (e) => {
        if (e.data) appendLog(e.data);
      };
      source.onerror = () => {
        setTimeout(connectSSE, 3000);
      };
    }

    async function checkStatus() {
      try {
        const res = await fetch('/api/status');
        const data = await res.json();
        if (data.running) {
          statusText.textContent = 'Process Running: ' + data.task;
          statusBadge.className = 'flex items-center space-x-2 px-3 py-1.5 rounded-full bg-amber-500/10 border border-amber-500/30 text-amber-400 text-xs font-semibold';
          stopBtn.classList.remove('hidden');
        } else {
          statusText.textContent = 'System Ready (Idle)';
          statusBadge.className = 'flex items-center space-x-2 px-3 py-1.5 rounded-full bg-emerald-500/10 border border-emerald-500/30 text-emerald-400 text-xs font-semibold';
          stopBtn.classList.add('hidden');
        }
      } catch (err) {}
    }

    async function fetchAccounts() {
      try {
        const res = await fetch('/api/accounts');
        const list = await res.json();
        document.getElementById('accCount').textContent = list.length;
        const squads = Math.floor(list.length / 4);
        const remainder = list.length % 4;
        let badgeText = squads + (squads !== 1 ? ' Squads' : ' Squad');
        if (remainder > 0) {
          badgeText += ' (+' + remainder + ' waiting)';
        }
        const badgeEl = document.getElementById('squadBadge');
        if (badgeEl) badgeEl.textContent = badgeText;
        const readyEl = document.getElementById('readySquadsText');
        if (readyEl) readyEl.textContent = squads + (squads !== 1 ? ' Squads (' : ' Squad (') + (squads * 4) + ' bots)';
        const container = document.getElementById('accountsTable');
        if (list.length === 0) {
          container.innerHTML = '<p class="text-gray-500 py-3 text-center">No accounts found in accs.txt.</p>';
          return;
        }
        container.innerHTML = list.map(acc => `
          <div class="py-2 flex items-center justify-between">
            <div class="flex items-center space-x-2">
              <span class="text-gray-500 font-mono">#${acc.index}</span>
              <span class="text-gray-200 font-mono font-medium">UID: ${acc.uid}</span>
              <span class="px-1.5 py-0.5 rounded bg-gray-800 text-gray-400 text-[10px]">${acc.region}</span>
            </div>
            <button onclick="deleteAccount(${acc.index})" class="text-red-400 hover:text-red-300 text-xs">Remove</button>
          </div>
        `).join('');
      } catch (e) {}
    }

    async function startMatches() {
      const rounds = document.getElementById('matchRounds').value || 5;
      appendLog(`[PANEL] Requesting to launch ${rounds} match(es)...`);
      const res = await fetch('/api/run/matches', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({rounds: parseInt(rounds)})
      });
      const data = await res.json();
      if (!res.ok) alert(data.error || 'Failed to start matches');
      checkStatus();
    }

    async function generateAccounts() {
      const count = document.getElementById('genCount').value || 4;
      const name = document.getElementById('genName').value || 'Guest';
      appendLog(`[PANEL] Requesting to generate ${count} guest accounts with name '${name}'...`);
      const res = await fetch('/api/run/generate', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({count: parseInt(count), name: name})
      });
      const data = await res.json();
      if (!res.ok) alert(data.error || 'Failed to generate accounts');
      checkStatus();
    }

    async function stopProcess() {
      await fetch('/api/run/stop', {method: 'POST'});
      appendLog('[PANEL] Stop signal sent.');
      setTimeout(checkStatus, 1000);
    }

    async function addAccount() {
      const input = document.getElementById('newAccountLine');
      const val = input.value.trim();
      if (!val) return;
      await fetch('/api/accounts', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({line: val})
      });
      input.value = '';
      fetchAccounts();
    }

    async function deleteAccount(idx) {
      if (!confirm('Remove account #' + idx + '?')) return;
      await fetch('/api/accounts?index=' + idx, {method: 'DELETE'});
      fetchAccounts();
    }

    connectSSE();
    fetchAccounts();
    setInterval(checkStatus, 3000);

    function copyGuildUid() {
      const input = document.getElementById('guildUidInput');
      const val = input.value.trim();
      if (!val) {
        document.getElementById('guildStatus').textContent = 'Please enter a Guild UID first.';
        return;
      }
      navigator.clipboard.writeText(val).then(() => {
        document.getElementById('guildStatus').textContent = 'Guild UID copied to clipboard!';
        setTimeout(() => { document.getElementById('guildStatus').textContent = ''; }, 3000);
      }).catch(() => {
        input.select();
        document.execCommand('copy');
        document.getElementById('guildStatus').textContent = 'Guild UID copied!';
        setTimeout(() => { document.getElementById('guildStatus').textContent = ''; }, 3000);
      });
    }

    function saveGuildUid() {
      const val = document.getElementById('guildUidInput').value.trim();
      if (val) {
        localStorage.setItem('saved_guild_uid', val);
        document.getElementById('guildStatus').textContent = 'Guild UID saved locally.';
        setTimeout(() => { document.getElementById('guildStatus').textContent = ''; }, 3000);
      }
    }

    window.addEventListener('DOMContentLoaded', () => {
      const saved = localStorage.getItem('saved_guild_uid');
      if (saved) {
        const inp = document.getElementById('guildUidInput');
        if (inp) inp.value = saved;
      }
    });

  </script>
</body>
</html>
"""

async def index_handler(request):
    return web.Response(text=HTML_PAGE, content_type="text/html")

async def status_handler(request):
    running = current_process is not None and current_process.returncode is None
    task_name = getattr(current_process, "_task_name", "Running") if running else "Idle"
    return web.json_response({"running": running, "task": task_name})

async def accounts_get_handler(request):
    return web.json_response(load_saved_accounts())

async def accounts_post_handler(request):
    data = await request.json()
    line = data.get("line", "").strip()
    if line:
        with open(ACCS_FILE, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    return web.json_response({"success": True})

async def accounts_delete_handler(request):
    idx = int(request.query.get("index", -1))
    accounts = load_saved_accounts()
    if 1 <= idx <= len(accounts):
        del accounts[idx - 1]
        with open(ACCS_FILE, "w", encoding="utf-8") as f:
            for acc in accounts:
                f.write(acc["raw"] + "\n")
    return web.json_response({"success": True})

async def run_matches_handler(request):
    global current_process
    if current_process is not None and current_process.returncode is None:
        return web.json_response({"error": "Another task is already running"}, status=400)

    data = await request.json()
    rounds = int(data.get("rounds", 5))

    broadcast_log(f"--- Starting BR Matches ({rounds} rounds) ---")

    # Command: run app.py with option '3', match rounds, then '0'
    cmd = [sys.executable, "-u", str(ROOT / "app.py")]
    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
        cwd=str(ROOT)
    )
    proc._task_name = f"BR Matches ({rounds})"
    current_process = proc

    # Provide menu inputs: choice 3 -> rounds -> 0
    input_data = f"3\n{rounds}\n0\n".encode()
    if proc.stdin:
        proc.stdin.write(input_data)
        await proc.stdin.drain()

    asyncio.create_task(read_stream(proc.stdout, ""))
    asyncio.create_task(read_stream(proc.stderr, "[ERR] "))

    async def wait_done():
        global current_process
        await proc.wait()
        broadcast_log(f"--- Match Process Finished (Exit code {proc.returncode}) ---")
        if current_process == proc:
            current_process = None

    asyncio.create_task(wait_done())
    return web.json_response({"started": True, "rounds": rounds})

async def run_generate_handler(request):
    global current_process
    if current_process is not None and current_process.returncode is None:
        return web.json_response({"error": "Another task is already running"}, status=400)

    data = await request.json()
    count = int(data.get("count", 4))
    name = str(data.get("name", "Guest")).strip()

    broadcast_log(f"--- Generating {count} Guest Account(s) ---")

    cmd = [sys.executable, "-u", str(ROOT / "generate_accounts.py")]
    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
        cwd=str(ROOT)
    )
    proc._task_name = f"Gen Accounts ({count})"
    current_process = proc

    # Input: count, then name
    input_data = f"{count}\n{name}\n".encode()
    if proc.stdin:
        proc.stdin.write(input_data)
        await proc.stdin.drain()

    asyncio.create_task(read_stream(proc.stdout, ""))
    asyncio.create_task(read_stream(proc.stderr, "[ERR] "))

    async def wait_done():
        global current_process
        await proc.wait()
        broadcast_log(f"--- Account Generation Finished (Exit code {proc.returncode}) ---")
        if current_process == proc:
            current_process = None

    asyncio.create_task(wait_done())
    return web.json_response({"started": True, "count": count})

async def run_stop_handler(request):
    global current_process
    if current_process and current_process.returncode is None:
        try:
            current_process.terminate()
            broadcast_log("--- Sent SIGTERM to running process ---")
        except Exception as e:
            broadcast_log(f"[ERR] Failed to terminate: {e}")
    return web.json_response({"success": True})

async def sse_logs_handler(request):
    response = web.StreamResponse(
        status=200,
        reason='OK',
        headers={
            'Content-Type': 'text/event-stream',
            'Cache-Control': 'no-cache',
            'Connection': 'keep-alive',
            'Access-Control-Allow-Origin': '*'
        }
    )
    await response.prepare(request)

    queue = asyncio.Queue()
    log_subscribers.add(queue)

    try:
        # Send recent logs
        for l in recent_logs:
            await response.write(f"data: {l}\n\n".encode('utf-8'))

        while True:
            line = await queue.get()
            await response.write(f"data: {line}\n\n".encode('utf-8'))
    except (asyncio.CancelledError, ConnectionResetError):
        pass
    finally:
        log_subscribers.discard(queue)

    return response


# --- Authentication Configuration ---
ADMIN_USER = os.environ.get("ADMIN_USER", "")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")
AUTH_SECRET = os.environ.get("AUTH_SECRET", "decoded-nikhil-panel-secret-2026")

def compute_auth_token():
    raw = f"{ADMIN_USER}:{ADMIN_PASSWORD}:{AUTH_SECRET}"
    return hashlib.sha256(raw.encode()).hexdigest()

def is_auth_enabled():
    return bool(ADMIN_USER or ADMIN_PASSWORD)

def is_request_authenticated(request):
    if not is_auth_enabled():
        return True
    
    # 1. Cookie check
    token = request.cookies.get("panel_auth")
    if token and hmac.compare_digest(token, compute_auth_token()):
        return True
        
    # 2. HTTP Basic Auth fallback
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Basic "):
        import base64
        try:
            decoded = base64.b64decode(auth_header[6:]).decode("utf-8")
            u, p = decoded.split(":", 1)
            if hmac.compare_digest(u, ADMIN_USER) and hmac.compare_digest(p, ADMIN_PASSWORD):
                return True
        except Exception:
            pass
            
    return False

@web.middleware
async def auth_middleware(request, handler):
    # Public endpoints
    if request.path in ("/login", "/api/login"):
        return await handler(request)
        
    if not is_request_authenticated(request):
        if request.path.startswith("/api/"):
            return web.json_response({"error": "Unauthorized. Please login."}, status=401)
        raise web.HTTPFound("/login")
        
    return await handler(request)

LOGIN_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Login - Decoded Nikhil Panel</title>
  <script src="https://cdn.tailwindcss.com"></script>
  <style>
    @import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600;700&family=Inter:wght@400;600;700&display=swap');
    body { font-family: 'Inter', sans-serif; }
    .mono { font-family: 'JetBrains Mono', monospace; }
  </style>
</head>
<body class="bg-gray-950 text-gray-100 min-h-screen flex items-center justify-center p-4">
  <div class="w-full max-w-md bg-gray-900/90 border border-gray-800 rounded-3xl p-6 sm:p-8 shadow-2xl backdrop-blur space-y-6">
    <div class="text-center space-y-3">
      <div class="w-20 h-20 mx-auto filter drop-shadow-[0_0_20px_rgba(56,189,248,0.45)] transition-transform duration-300 hover:scale-105">
        <svg viewBox="0 0 120 120" fill="none" xmlns="http://www.w3.org/2000/svg" class="w-full h-full">
  <defs>
    <linearGradient id="shieldGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#00f2fe"/>
      <stop offset="50%" stop-color="#4facfe"/>
      <stop offset="100%" stop-color="#7f00ff"/>
    </linearGradient>
    <linearGradient id="coreGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#38bdf8"/>
      <stop offset="50%" stop-color="#818cf8"/>
      <stop offset="100%" stop-color="#c084fc"/>
    </linearGradient>
    <linearGradient id="darkBg" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#0f172a"/>
      <stop offset="100%" stop-color="#020617"/>
    </linearGradient>
    <filter id="neonGlow" x="-20%" y="-20%" width="140%" height="140%">
      <feDropShadow dx="0" dy="0" stdDeviation="4" flood-color="#38bdf8" flood-opacity="0.6"/>
    </filter>
  </defs>
  <!-- Outer Cyber Hex Shield -->
  <polygon points="60,6 110,30 110,78 60,114 10,78 10,30" fill="url(#darkBg)" stroke="url(#shieldGrad)" stroke-width="3" filter="url(#neonGlow)"/>
  <!-- Tech Circuit Accent Ring -->
  <polygon points="60,15 101,35 101,73 60,103 19,73 19,35" fill="none" stroke="#38bdf8" stroke-width="1.2" stroke-dasharray="8 4" opacity="0.45"/>
  <!-- Corner Tech Accents -->
  <line x1="60" y1="6" x2="60" y2="15" stroke="#38bdf8" stroke-width="2"/>
  <line x1="10" y1="30" x2="19" y2="35" stroke="#38bdf8" stroke-width="2"/>
  <line x1="110" y1="30" x2="101" y2="35" stroke="#38bdf8" stroke-width="2"/>
  <line x1="110" y1="78" x2="101" y2="73" stroke="#818cf8" stroke-width="2"/>
  <line x1="10" y1="78" x2="19" y2="73" stroke="#818cf8" stroke-width="2"/>
  <line x1="60" y1="114" x2="60" y2="103" stroke="#c084fc" stroke-width="2"/>
  <!-- Cyber Wings / Crossbars -->
  <path d="M28 42 L42 42 L48 50 L34 50 Z" fill="url(#coreGrad)" opacity="0.75"/>
  <path d="M92 42 L78 42 L72 50 L86 50 Z" fill="url(#coreGrad)" opacity="0.75"/>
  <path d="M25 54 L38 54 L44 60 L31 60 Z" fill="url(#coreGrad)" opacity="0.6"/>
  <path d="M95 54 L82 54 L76 60 L89 60 Z" fill="url(#coreGrad)" opacity="0.6"/>
  <path d="M30 64 L40 64 L44 68 L34 68 Z" fill="url(#coreGrad)" opacity="0.45"/>
  <path d="M90 64 L80 64 L76 68 L86 68 Z" fill="url(#coreGrad)" opacity="0.45"/>
  <!-- Center Aggressive Cyber Lightning / Crest -->
  <path d="M64 22 L40 56 L56 56 L50 94 L80 50 L62 50 Z" fill="url(#shieldGrad)" filter="url(#neonGlow)"/>
  <!-- Center Glowing Nodes -->
  <circle cx="60" cy="53" r="2.5" fill="#ffffff"/>
  <circle cx="60" cy="18" r="2" fill="#38bdf8"/>
  <circle cx="60" cy="98" r="2" fill="#c084fc"/>
</svg>
      </div>
      <div>
        <h1 class="text-2xl sm:text-3xl font-extrabold bg-gradient-to-r from-cyan-400 via-blue-400 to-indigo-400 bg-clip-text text-transparent tracking-wide">
          Decoded Nikhil
        </h1>
        <p class="text-xs text-gray-400 mt-1">BR Rank Squad Control - Secure Admin Login</p>
      </div>
      <div>
        <a href="https://t.me/Decoxed_nxkhil0" target="_blank" rel="noopener noreferrer" class="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-full bg-sky-500/10 hover:bg-sky-500/20 border border-sky-500/30 hover:border-sky-400/50 text-sky-400 text-xs font-semibold shadow transition transform hover:scale-105">
          <svg class="w-3.5 h-3.5 fill-current" viewBox="0 0 24 24"><path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm4.64 6.8c-.15 1.58-.8 5.42-1.13 7.19-.14.75-.42 1-.68 1.03-.58.05-1.02-.38-1.58-.75-.88-.58-1.38-.94-2.23-1.5-.99-.65-.35-1.01.22-1.59.15-.15 2.71-2.48 2.76-2.69a.2.2 0 00-.05-.18c-.06-.05-.14-.03-.21-.02-.09.02-1.49.95-4.22 2.79-.4.27-.76.41-1.08.4-.36-.01-1.04-.2-1.55-.37-.63-.2-1.12-.31-1.08-.66.02-.18.27-.36.75-.55 2.92-1.27 4.86-2.11 5.83-2.51 2.78-1.16 3.35-1.36 3.73-1.36.08 0 .27.02.39.12.1.08.13.19.14.27-.01.06.01.24 0 .38z"/></svg>
          <span>Telegram @Decoxed_nxkhil0</span>
        </a>
      </div>
    </div>

    <form id="loginForm" onsubmit="handleLogin(event)" class="space-y-4">
      <div class="space-y-1.5">
        <label class="text-xs font-medium text-gray-300">Admin Username</label>
        <input type="text" id="username" required placeholder="Enter username" class="w-full bg-gray-950 border border-gray-700 rounded-xl px-4 py-2.5 text-sm text-gray-200 focus:outline-none focus:border-cyan-500 transition">
      </div>

      <div class="space-y-1.5">
        <label class="text-xs font-medium text-gray-300">Admin Password</label>
        <input type="password" id="password" required placeholder="Enter password" class="w-full bg-gray-950 border border-gray-700 rounded-xl px-4 py-2.5 text-sm text-gray-200 focus:outline-none focus:border-cyan-500 transition">
      </div>

      <div id="loginError" class="hidden text-xs text-red-400 bg-red-950/40 border border-red-800/50 p-2.5 rounded-xl text-center"></div>

      <button type="submit" id="submitBtn" class="w-full bg-gradient-to-r from-cyan-500 via-blue-600 to-indigo-600 hover:from-cyan-400 hover:to-indigo-500 text-white font-semibold py-2.5 rounded-xl shadow-lg shadow-blue-500/25 text-sm transition">
        🔒 Login to Dashboard
      </button>
    </form>

    <div class="pt-3 border-t border-gray-800/80 text-center">
      <a href="https://t.me/Decoxed_nxkhil0" target="_blank" rel="noopener noreferrer" class="text-xs text-gray-400 hover:text-sky-300 transition inline-flex items-center gap-1.5">
        <svg class="w-3.5 h-3.5 fill-current" viewBox="0 0 24 24"><path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm4.64 6.8c-.15 1.58-.8 5.42-1.13 7.19-.14.75-.42 1-.68 1.03-.58.05-1.02-.38-1.58-.75-.88-.58-1.38-.94-2.23-1.5-.99-.65-.35-1.01.22-1.59.15-.15 2.71-2.48 2.76-2.69a.2.2 0 00-.05-.18c-.06-.05-.14-.03-.21-.02-.09.02-1.49.95-4.22 2.79-.4.27-.76.41-1.08.4-.36-.01-1.04-.2-1.55-.37-.63-.2-1.12-.31-1.08-.66.02-.18.27-.36.75-.55 2.92-1.27 4.86-2.11 5.83-2.51 2.78-1.16 3.35-1.36 3.73-1.36.08 0 .27.02.39.12.1.08.13.19.14.27-.01.06.01.24 0 .38z"/></svg>
        <span>Join Telegram: <span class="text-sky-400 underline">t.me/Decoxed_nxkhil0</span></span>
      </a>
    </div>
  </div>

  <script>
    async function handleLogin(e) {
      e.preventDefault();
      const u = document.getElementById('username').value.trim();
      const p = document.getElementById('password').value;
      const errBox = document.getElementById('loginError');
      const btn = document.getElementById('submitBtn');
      
      errBox.classList.add('hidden');
      btn.disabled = true;
      btn.textContent = 'Verifying...';
      
      try {
        const res = await fetch('/api/login', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ username: u, password: p })
        });
        const data = await res.json();
        if (res.ok && data.ok) {
          window.location.href = '/';
        } else {
          errBox.textContent = data.error || 'Invalid username or password';
          errBox.classList.remove('hidden');
        }
      } catch (err) {
        errBox.textContent = 'Network or server error';
        errBox.classList.remove('hidden');
      } finally {
        btn.disabled = false;
        btn.textContent = '🔒 Login to Dashboard';
      }
    }
  </script>
</body>
</html>
"""

async def login_page_handler(request):
    if is_request_authenticated(request):
        raise web.HTTPFound("/")
    return web.Response(text=LOGIN_HTML, content_type="text/html")

async def login_api_handler(request):
    try:
        data = await request.json()
    except Exception:
        return web.json_response({"error": "Invalid request format"}, status=400)
    
    u = str(data.get("username", "")).strip()
    p = str(data.get("password", "")).strip()
    
    if not is_auth_enabled():
        return web.json_response({"ok": True})
        
    admin_u = os.environ.get("ADMIN_USER", "")
    admin_p = os.environ.get("ADMIN_PASSWORD", "")
    
    if hmac.compare_digest(u, admin_u) and hmac.compare_digest(p, admin_p):
        resp = web.json_response({"ok": True})
        token = compute_auth_token()
        resp.set_cookie("panel_auth", token, max_age=86400*30, httponly=True, samesite="Lax")
        return resp
    else:
        return web.json_response({"error": "Invalid username or password"}, status=401)

async def logout_handler(request):
    resp = web.HTTPFound("/login")
    resp.del_cookie("panel_auth")
    return resp


def create_app():
    app = web.Application(middlewares=[auth_middleware])
    app.router.add_get("/", index_handler)
    app.router.add_get("/login", login_page_handler)
    app.router.add_post("/api/login", login_api_handler)
    app.router.add_get("/logout", logout_handler)

    app.router.add_get("/api/status", status_handler)
    app.router.add_get("/api/accounts", accounts_get_handler)
    app.router.add_post("/api/accounts", accounts_post_handler)
    app.router.add_delete("/api/accounts", accounts_delete_handler)
    app.router.add_post("/api/run/matches", run_matches_handler)
    app.router.add_post("/api/run/generate", run_generate_handler)
    app.router.add_post("/api/run/stop", run_stop_handler)
    app.router.add_get("/api/logs/stream", sse_logs_handler)
    return app

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    print(f"Starting Decoded Nikhil Web Panel on port {port}...")
    app = create_app()
    web.run_app(app, host="0.0.0.0", port=port)
