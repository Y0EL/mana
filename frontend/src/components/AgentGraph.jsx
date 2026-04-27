import { useEffect, useRef, useState } from "react";
import * as d3 from "d3";
import {
  extractExpr, extractThought, stripToolCallXml, isOnlyToolCallXml,
  formatToolInput, formatToolOutput,
} from "../utils/parsers";

const API_URL = "http://localhost:8000";

// ── Agent registry ────────────────────────────────────────────────────────────
const AGENTS = [
  { id: "Master Orchestrator & Quality Gatekeeper",              short: "Master",       color: "#E8682A" },
  { id: "Expo & Event Intelligence Scout",                       short: "Scout",        color: "#3B82F6" },
  { id: "Expo Exhibitor Crawler",                                short: "Crawler",      color: "#8B5CF6" },
  { id: "Company Intelligence Analyst",                          short: "Intel",        color: "#10B981" },
  { id: "Intelligence Verification & Quality Assurance Analyst", short: "QA",           color: "#EF4444" },
  { id: "Technical & Commercial Proposal Specialist",            short: "Proposal",     color: "#F59E0B" },
  { id: "Knowledge Base Administrator",                          short: "KB Admin",     color: "#06B6D4" },
  { id: "Deep Entity Intelligence Agent",                        short: "Deep Intel",   color: "#EC4899" },
  { id: "News & Threat Intelligence Monitor",                    short: "News",         color: "#14b8a6" },
  { id: "Risk & Compliance Analyst",                             short: "Risk",         color: "#f43f5e" },
  { id: "QA & Self-Correction Specialist",                       short: "QA Fix",       color: "#a855f7" },
  // Segment 2: Correspondence agent
  { id: "Business Correspondence Specialist",                    short: "Surat",        color: "#0ea5e9" },
  // Segment 4: Synthesis agent
  { id: "Product Innovation & Technology Synthesis Specialist",  short: "Synthesis",    color: "#d946ef" },
];

const LINKS = [
  ["Master Orchestrator & Quality Gatekeeper", "Expo & Event Intelligence Scout"],
  ["Master Orchestrator & Quality Gatekeeper", "Expo Exhibitor Crawler"],
  ["Master Orchestrator & Quality Gatekeeper", "Company Intelligence Analyst"],
  ["Master Orchestrator & Quality Gatekeeper", "News & Threat Intelligence Monitor"],
  ["Master Orchestrator & Quality Gatekeeper", "Risk & Compliance Analyst"],
  ["Master Orchestrator & Quality Gatekeeper", "Business Correspondence Specialist"],
  ["Master Orchestrator & Quality Gatekeeper", "Product Innovation & Technology Synthesis Specialist"],
  ["Expo & Event Intelligence Scout", "Expo Exhibitor Crawler"],
  ["Expo Exhibitor Crawler", "Intelligence Verification & Quality Assurance Analyst"],
  ["Expo Exhibitor Crawler", "QA & Self-Correction Specialist"],
  ["Company Intelligence Analyst", "Intelligence Verification & Quality Assurance Analyst"],
  ["Intelligence Verification & Quality Assurance Analyst", "Technical & Commercial Proposal Specialist"],
  ["Intelligence Verification & Quality Assurance Analyst", "Knowledge Base Administrator"],
  ["Intelligence Verification & Quality Assurance Analyst", "QA & Self-Correction Specialist"],
  ["Technical & Commercial Proposal Specialist", "Knowledge Base Administrator"],
  ["QA & Self-Correction Specialist", "Expo Exhibitor Crawler"],
  // Correspondence flow
  ["Business Correspondence Specialist", "Intelligence Verification & Quality Assurance Analyst"],
  // Synthesis → Proposal flow
  ["Product Innovation & Technology Synthesis Specialist", "Technical & Commercial Proposal Specialist"],
  ["Company Intelligence Analyst", "Product Innovation & Technology Synthesis Specialist"],
];

// ── Entity node constants ─────────────────────────────────────────────────────
const R          = 28;
const RE_EXPO    = 14;
const RE_COMPANY = 10;
const BW = 210;
const BH = 62;

const VT_COLORS = {
  safe:       "#22c55e",
  suspicious: "#f59e0b",
  malicious:  "#ef4444",
  unknown:    "#64748b",
};
const EXPO_COLOR = "#6366f1";

function entityColor(entity) {
  if (entity.entity_type === "expo") return EXPO_COLOR;
  return VT_COLORS[entity.vt_status] || VT_COLORS.unknown;
}

/** Build full link array (agent-agent + agent-entity + company-expo). */
function buildAllLinks(allNodes) {
  const nodeById = Object.fromEntries(allNodes.map(n => [n.id, n]));
  const links = [];
  for (const [s, t] of LINKS) {
    if (nodeById[s] && nodeById[t]) links.push({ source: s, target: t, linkType: "agent-agent" });
  }
  for (const n of allNodes) {
    if (n.nodeType !== "entity") continue;
    if (n.agent && nodeById[n.agent]) links.push({ source: n.agent, target: n.id, linkType: "agent-entity" });
  }
  for (const n of allNodes) {
    if (n.nodeType !== "entity" || n.entity_type !== "company" || !n.expo) continue;
    const expoNode = allNodes.find(e => e.nodeType === "entity" && e.entity_type === "expo" && e.name === n.expo);
    if (expoNode) links.push({ source: n.id, target: expoNode.id, linkType: "company-expo" });
  }
  return links;
}

// ── Hierarchical flow layout ──────────────────────────────────────────────────
const FLOW_LAYERS = [
  ["Master Orchestrator & Quality Gatekeeper"],
  [
    "Expo & Event Intelligence Scout",
    "Company Intelligence Analyst",
    "News & Threat Intelligence Monitor",
    "Risk & Compliance Analyst",
    "Deep Entity Intelligence Agent",
  ],
  ["Expo Exhibitor Crawler"],
  ["Intelligence Verification & Quality Assurance Analyst"],
  [
    "QA & Self-Correction Specialist",
    "Technical & Commercial Proposal Specialist",
    "Knowledge Base Administrator",
  ],
];

function computeFlowLayout(W, H) {
  const padX = 72;
  const padY = 60;
  const usableH = H - padY * 2;
  const usableW = W - padX * 2;
  const layerH  = usableH / (FLOW_LAYERS.length - 1);
  const positions = {};
  FLOW_LAYERS.forEach((layer, li) => {
    const y = padY + li * layerH;
    if (layer.length === 1) {
      positions[layer[0]] = { x: W / 2, y };
    } else {
      const step = usableW / (layer.length - 1);
      layer.forEach((id, i) => {
        positions[id] = { x: padX + i * step, y };
      });
    }
  });
  return positions;
}

// ── Speech bubble helpers ─────────────────────────────────────────────────────
const MASTER_FILLERS = [
  "Sedang menunggu laporan masuk dari lapangan...",
  "Tim sudah on the way, tinggal tunggu laporan masuk...",
  "Delegasi selesai, sekarang pantau dari command center...",
  "Biarkan spesialis yang handle, saya koordinasi dari sini...",
  "Tugasnya sudah dibagi, tinggal quality check nanti...",
  "Hmm, sambil nunggu mungkin saya review brief lagi...",
  "Agent sudah bekerja keras, saya monitoring situasi...",
  "Santai dulu, tim saya handal kok. Tinggal nunggu...",
  "Loading intel... eh maksudnya, nunggu laporan dari lapangan...",
  "Udah saya serahin ke yang ahli, validasi belakangan...",
  "Sebentar ya, tim lagi sibuk crawling data di luar...",
  "Kayaknya butuh waktu ini, sambil nunggu ngitung langkah...",
  "Delegasi sukses! Sekarang stand by sambil ngecek strategi...",
  "Tim sedang hunting intel, saya di sini koordinasi...",
  "Sambil nunggu, saya susun poin-poin untuk review nanti...",
];

function getSpeech(lastEvent, agentId, fillerTick = 0, lastExpr = null) {
  if (!lastEvent) return null;
  const { type, tool, input, output } = lastEvent;
  if (type === "llm_reply") {
    if (isOnlyToolCallXml(output)) return null;
    const stripped = stripToolCallXml(output || "");
    const { expr } = extractExpr(stripped);
    if (expr) return expr;
    const thought = extractThought(output || "");
    if (thought) return thought;
    return null;
  }
  if (type === "tool_start") {
    const isMaster = agentId === "Master Orchestrator & Quality Gatekeeper";
    const isDeleg  = tool === "delegate_work_to_coworker" || tool === "ask_question_to_coworker";
    if (isMaster && isDeleg) return MASTER_FILLERS[fillerTick % MASTER_FILLERS.length];
    if (lastExpr) return lastExpr;
    const label = formatToolInput(tool, input || "");
    if (label) return label + "...";
    return null;
  }
  if (type === "tool_done") {
    const label = formatToolOutput(tool, output || "");
    if (label) return label;
    return null;
  }
  return null;
}

function getBubbleStyle(lastEvent) {
  if (!lastEvent) return { fill: "#fffbf0", stroke: "#fde68a" };
  const { type } = lastEvent;
  if (type === "tool_start") return { fill: "#faf5ff", stroke: "#c4b5fd" };
  if (type === "tool_done")  return { fill: "#f0fdf4", stroke: "#86efac" };
  if (type === "agent_done") return { fill: "#f0fdf4", stroke: "#86efac" };
  return { fill: "#fffbf0", stroke: "#fde68a" };
}

// ── VT label map ─────────────────────────────────────────────────────────────
const VT_LABEL = { safe: "SAFE", suspicious: "SUSPICIOUS", malicious: "MALICIOUS", unknown: "UNKNOWN" };

// ── Component ─────────────────────────────────────────────────────────────────
export default function AgentGraph({
  agentStates,
  selectedAgent,
  onSelect,
  revealedAgents = new Set(),
  entityFlashes  = {},
  entities       = [],
  selectedEntity = null,
  onSelectEntity = null,
}) {
  const svgRef         = useRef(null);
  const simRef         = useRef(null);
  const gELinksRef     = useRef(null);
  const gENodesRef     = useRef(null);
  const flashedRef      = useRef({});
  const onSelectEntRef  = useRef(onSelectEntity);
  const setTooltipRef   = useRef(null);
  const setArrangedRef  = useRef(null);

  const [fillerTick, setFillerTick] = useState(0);
  const [tooltip,    setTooltip]    = useState(null);
  const [arranged,   setArranged]   = useState(false);

  useEffect(() => { onSelectEntRef.current = onSelectEntity; }, [onSelectEntity]);
  useEffect(() => { setTooltipRef.current  = setTooltip; });
  useEffect(() => { setArrangedRef.current = setArranged; });
  useEffect(() => {
    const t = setInterval(() => setFillerTick(v => v + 1), 8000);
    return () => clearInterval(t);
  }, []);

  // ── Init simulation (once) ──────────────────────────────────────────────────
  useEffect(() => {
    const el = svgRef.current;
    if (!el) return;
    const W = el.clientWidth  || 540;
    const H = el.clientHeight || 480;

    const svg = d3.select(el);
    svg.selectAll("*").remove();

    const root = svg.append("g").attr("class", "sim-root");
    svg.call(
      d3.zoom().scaleExtent([0.22, 3])
        .on("zoom", e => root.attr("transform", e.transform))
    );

    // Layer order: agent edges → entity links → flow dots → entity nodes → agent nodes (top)
    const gAgentEdges = root.append("g");
    const gELinks     = root.append("g");
    const gFlowDots   = root.append("g");
    const gENodes     = root.append("g");
    const gAgentNodes = root.append("g");

    gELinksRef.current = gELinks;
    gENodesRef.current = gENodes;

    const agentNodes = AGENTS.map(a => ({ ...a, nodeType: "agent" }));
    const agentLinks = LINKS.map(([s, t]) => ({ source: s, target: t, linkType: "agent-agent" }));

    const sim = d3.forceSimulation(agentNodes)
      .force("link",    d3.forceLink(agentLinks).id(d => d.id).distance(130).strength(0.5))
      // Per-node charge: entities repel very lightly, agents strongly
      .force("charge",  d3.forceManyBody().strength(d => d.nodeType === "entity" ? -12 : -260))
      .force("center",  d3.forceCenter(W / 2, H / 2))
      // Separate collision radii per node type
      .force("collide", d3.forceCollide(d =>
        d.nodeType === "entity"
          ? (d.entity_type === "expo" ? RE_EXPO + 5 : RE_COMPANY + 4)
          : R + 28
      ))
      .alphaDecay(0.022);

    simRef.current = sim;

    // Agent edges
    const edgeSel = gAgentEdges.selectAll("path.edge")
      .data(agentLinks).join("path")
      .attr("class", "edge")
      .attr("stroke", "#e2e8f0").attr("stroke-width", 1.5).attr("fill", "none");

    // Flow dots
    const flowDots = gFlowDots.selectAll("circle.flow-dot")
      .data(agentLinks).join("circle")
      .attr("class", "flow-dot")
      .attr("r", 4).attr("fill", "#E8682A").attr("opacity", 0);

    // Agent node groups
    const nodeSel = gAgentNodes.selectAll("g.node")
      .data(agentNodes).join("g")
      .attr("class", "node")
      .style("cursor", "pointer")
      .on("click", (_, d) => onSelect(d.id))
      .on("mouseenter", function(_, d) {
        const bub = d3.select(this).select(".speech-bub");
        if (bub.property("_autohidden") && d3.select(this).property("_isDone")) {
          const fo = bub.select(".bub-fo").node();
          if (fo) fo.innerHTML = `<div xmlns="http://www.w3.org/1999/xhtml" style="font-size:11px;font-style:italic;color:#065f46;line-height:1.45;font-family:system-ui,sans-serif;">Selesai! Tugas saya sudah selesai dikerjakan.</div>`;
          bub.select(".bub-bg").attr("fill", "#f0fdf4").attr("stroke", "#86efac");
          bub.select(".bub-tail").attr("fill", "#f0fdf4").attr("stroke", "#86efac");
          bub.transition().duration(150).style("opacity", 1);
        }
      })
      .on("mouseleave", function() {
        const bub = d3.select(this).select(".speech-bub");
        if (bub.property("_autohidden")) bub.transition().duration(300).style("opacity", 0);
      })
      .call(
        d3.drag()
          .on("start", (e, d) => { if (!e.active) sim.alphaTarget(0.3).restart(); d.fx = d.x; d.fy = d.y; })
          .on("drag",  (e, d) => { d.fx = e.x; d.fy = e.y; })
          .on("end",   (e, d) => { if (!e.active) sim.alphaTarget(0); d.fx = null; d.fy = null; setArrangedRef.current?.(false); })
      );

    nodeSel.style("opacity", 0.28);

    nodeSel.append("circle").attr("class", "entity-burst-ring")
      .attr("r", R + 2).attr("fill", "none").attr("stroke-width", 2).attr("opacity", 0);
    nodeSel.append("circle").attr("class", "pulse-ring-d3")
      .attr("r", R + 10).attr("fill", "none").attr("stroke-width", 2).attr("opacity", 0);
    nodeSel.append("circle").attr("class", "sel-ring")
      .attr("r", R + 5).attr("fill", "none").attr("stroke-width", 2).attr("opacity", 0);
    nodeSel.append("circle").attr("class", "main-circle")
      .attr("r", R).attr("fill", "#fff").attr("stroke", "#e2e8f0").attr("stroke-width", 1.5);
    nodeSel.append("text").attr("class", "node-label")
      .attr("text-anchor", "middle").attr("dominant-baseline", "middle")
      .attr("font-size", 10).attr("font-weight", "600").attr("fill", "#94a3b8");

    nodeSel.each(function() {
      const gn  = d3.select(this);
      const bub = gn.append("g").attr("class", "speech-bub").style("opacity", 0).style("pointer-events", "none");
      bub.append("rect").attr("class", "bub-bg")
        .attr("x", 0).attr("y", 0).attr("width", BW).attr("height", BH)
        .attr("rx", 10).attr("fill", "#fffbf0").attr("stroke", "#fde68a").attr("stroke-width", 1.5)
        .style("filter", "drop-shadow(0 2px 8px rgba(0,0,0,0.10))");
      bub.append("path").attr("class", "bub-tail").attr("d", "M0,0 L0,0 L0,0")
        .attr("fill", "#fffbf0").attr("stroke", "#fde68a").attr("stroke-width", 1.5);
      bub.append("foreignObject").attr("x", 10).attr("y", 8)
        .attr("width", BW - 20).attr("height", BH - 16).attr("class", "bub-fo");
    });

    sim.on("tick", () => {
      edgeSel.attr("d", d => `M${d.source.x},${d.source.y} L${d.target.x},${d.target.y}`);
      flowDots
        .attr("cx", d => (d.source.x + d.target.x) / 2)
        .attr("cy", d => (d.source.y + d.target.y) / 2);
      nodeSel.attr("transform", d => `translate(${d.x},${d.y})`);

      gENodes.selectAll("g.enode")
        .attr("transform", d => `translate(${Math.round(d.x)},${Math.round(d.y)})`);
      gELinks.selectAll("line.elink")
        .attr("x1", d => d.source.x ?? 0).attr("y1", d => d.source.y ?? 0)
        .attr("x2", d => d.target.x ?? 0).attr("y2", d => d.target.y ?? 0);

      nodeSel.each(function(d) {
        const above = d.y < H * 0.42;
        const bx    = d.x < BW / 2 + 20 ? -R : d.x > W - BW / 2 - 20 ? -(BW - R) : -BW / 2;
        const by    = above ? (R + 10) : -(R + 16 + BH);
        const tailX = bx + BW / 2;
        const bub   = d3.select(this).select(".speech-bub");
        bub.select(".bub-bg").attr("x", bx).attr("y", by);
        bub.select(".bub-tail").attr("d", above
          ? `M${tailX - 8},${by} L${tailX},${by - 10} L${tailX + 8},${by}`
          : `M${tailX - 8},${by + BH} L${tailX},${by + BH + 10} L${tailX + 8},${by + BH}`
        );
        bub.select(".bub-fo").attr("x", bx + 10).attr("y", by + 8);
      });
    });

    return () => sim.stop();
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  // ── Add/update entity nodes when entities array changes ───────────────────
  useEffect(() => {
    const sim     = simRef.current;
    const gENodes = gENodesRef.current;
    const gELinks = gELinksRef.current;
    if (!sim || !gENodes || !gELinks) return;

    const allCurrent   = sim.nodes();
    const agentNodes   = allCurrent.filter(n => n.nodeType === "agent");
    const existingEnts = allCurrent.filter(n => n.nodeType === "entity");
    const existingIds  = new Set(existingEnts.map(n => n.id));

    // VT status updates on existing entity nodes
    let hasVtUpdate = false;
    existingEnts.forEach(d => {
      const fresh = entities.find(e => e.id === d.id);
      if (fresh && fresh.vt_status !== d.vt_status) {
        d.vt_status = fresh.vt_status;
        hasVtUpdate = true;
      }
    });
    if (hasVtUpdate) {
      gENodes.selectAll("g.enode").each(function(d) {
        const col = entityColor(d);
        d3.select(this).select(".enode-shape").attr("fill", col).attr("stroke", col);
        d3.select(this).select(".enode-label").attr("fill", col);
      });
    }

    const newEnts = entities
      .filter(e => !existingIds.has(e.id))
      .map(e => ({ ...e, nodeType: "entity" }));

    if (newEnts.length === 0) return;

    const el = svgRef.current;
    const W  = el?.clientWidth  || 540;
    const H  = el?.clientHeight || 480;

    // Spawn close to the discovering agent (tight cluster, not far away)
    newEnts.forEach(e => {
      const agentNode = agentNodes.find(n => n.id === e.agent);
      if (agentNode) {
        const angle = Math.random() * 2 * Math.PI;
        const dist  = 50 + Math.random() * 30;
        e.x = agentNode.x + Math.cos(angle) * dist;
        e.y = agentNode.y + Math.sin(angle) * dist;
      } else {
        e.x = W / 2 + (Math.random() - 0.5) * 120;
        e.y = H / 2 + (Math.random() - 0.5) * 100;
      }
    });

    const allNodes = [...agentNodes, ...existingEnts, ...newEnts];
    sim.nodes(allNodes);

    // Rebuild all links with stronger entity-link force to keep entities near agents
    const allLinks = buildAllLinks(allNodes);
    sim.force("link",
      d3.forceLink(allLinks).id(d => d.id)
        .distance(d => d.linkType === "agent-agent" ? 130 : d.linkType === "agent-entity" ? 52 : 38)
        .strength(d => d.linkType === "agent-agent" ? 0.5 : d.linkType === "agent-entity" ? 0.55 : 0.35)
    );

    // Entity links DOM
    const entityLinkData = allLinks.filter(l => l.linkType !== "agent-agent");
    gELinks.selectAll("line.elink")
      .data(entityLinkData, d => {
        const s = typeof d.source === "object" ? d.source.id : d.source;
        const t = typeof d.target === "object" ? d.target.id : d.target;
        return `${s}__${t}`;
      })
      .join(
        enter => enter.append("line")
          .attr("class", "elink")
          .attr("stroke-width", 1)
          .attr("opacity", 0.4)
          .attr("stroke", d => {
            if (d.linkType === "agent-entity") {
              const agId = typeof d.source === "object" ? d.source.id : d.source;
              return AGENTS.find(a => a.id === agId)?.color || "#64748b";
            }
            return "#94a3b8";
          })
          .attr("stroke-dasharray", d => d.linkType === "agent-entity" ? "4,3" : "2,2"),
        update => update,
        exit   => exit.remove()
      );

    // Entity nodes DOM
    gENodes.selectAll("g.enode")
      .data(allNodes.filter(n => n.nodeType === "entity"), d => d.id)
      .join(
        enter => {
          const ng = enter.append("g")
            .attr("class", "enode")
            .style("cursor", "grab")
            .style("opacity", 0)
            .on("click",     (_, d)     => onSelectEntRef.current?.(d))
            .on("mouseover", (event, d) => setTooltipRef.current?.({ x: event.pageX, y: event.pageY, entity: d }))
            .on("mouseout",  ()         => setTooltipRef.current?.(null))
            .call(
              d3.drag()
                .on("start", (e, d) => { if (!e.active) simRef.current?.alphaTarget(0.3).restart(); d.fx = d.x; d.fy = d.y; })
                .on("drag",  (e, d) => { d.fx = e.x; d.fy = e.y; })
                .on("end",   (e, d) => { if (!e.active) simRef.current?.alphaTarget(0); d.fx = null; d.fy = null; })
            );

          ng.each(function(d) {
            const nd  = d3.select(this);
            const col = entityColor(d);
            if (d.entity_type === "expo") {
              nd.append("path").attr("class", "enode-shape")
                .attr("d", `M0,${-RE_EXPO} L${RE_EXPO},0 L0,${RE_EXPO} L${-RE_EXPO},0 Z`)
                .attr("fill", col).attr("fill-opacity", 0.18)
                .attr("stroke", col).attr("stroke-width", 1.8);
            } else {
              nd.append("circle").attr("class", "enode-shape")
                .attr("r", RE_COMPANY)
                .attr("fill", col).attr("fill-opacity", 0.18)
                .attr("stroke", col).attr("stroke-width", 1.8);
            }
            // Outer glow ring for selected / hover effect
            nd.append("circle").attr("class", "enode-ring")
              .attr("r", (d.entity_type === "expo" ? RE_EXPO : RE_COMPANY) + 4)
              .attr("fill", "none").attr("stroke", col)
              .attr("stroke-width", 1).attr("opacity", 0);
            // Label
            nd.append("text").attr("class", "enode-label")
              .attr("text-anchor", "middle").attr("dominant-baseline", "middle")
              .attr("font-size", 7).attr("font-weight", "600")
              .attr("fill", col).attr("pointer-events", "none")
              .attr("y", (d.entity_type === "expo" ? RE_EXPO : RE_COMPANY) + 11)
              .text(d.name.length > 14 ? d.name.slice(0, 12) + "…" : d.name);
          });

          ng.transition().duration(500).style("opacity", 1);
          return ng;
        },
        update => update,
        exit   => exit.transition().duration(250).style("opacity", 0).remove()
      );

    // Low alpha restart — just enough to settle new nodes without disturbing existing ones
    sim.alpha(0.08).restart();
  }, [entities]);

  // ── Visual state update ───────────────────────────────────────────────────
  useEffect(() => {
    const el = svgRef.current;
    if (!el) return;
    const svg = d3.select(el);

    // Agent nodes
    svg.selectAll("g.node").each(function(d) {
      const node     = d3.select(this);
      const revealed = revealedAgents.has(d.id);
      const state    = agentStates[d.id];
      const status   = state?.status || "idle";
      const isWork   = status === "working";
      const isDone   = status === "done";
      const isSel    = selectedAgent === d.id;

      node.transition().duration(400).style("opacity", revealed ? 1 : 0.22);
      node.select(".main-circle")
        .attr("fill",         isWork ? d.color : isDone ? "#ecfdf5" : "#ffffff")
        .attr("stroke",       isWork ? d.color : isDone ? "#10B981" : isSel ? d.color : revealed ? "#cbd5e1" : "#e2e8f0")
        .attr("stroke-width", isSel ? 2.5 : 1.5)
        .attr("r",            isSel ? R + 2 : R);
      node.select(".node-label")
        .attr("fill",        isWork ? "#fff" : isDone ? "#10B981" : revealed ? "#64748b" : "#cbd5e1")
        .attr("font-weight", isWork || isSel ? "700" : "600")
        .text(d.short);
      node.select(".pulse-ring-d3")
        .attr("stroke", d.color).attr("opacity", isWork ? 0.35 : 0)
        .classed("pulsing", isWork);
      node.select(".sel-ring").attr("stroke", d.color).attr("opacity", isSel ? 0.5 : 0);
      node.property("_isDone", isDone);

      const bub     = node.select(".speech-bub");
      const lastEvt = state?.lastEvent;
      const speech  = revealed ? getSpeech(lastEvt, d.id, fillerTick, state?.lastExpr) : null;
      const style   = getBubbleStyle(lastEvt);
      bub.select(".bub-bg").attr("fill", style.fill).attr("stroke", style.stroke);
      bub.select(".bub-tail").attr("fill", style.fill).attr("stroke", style.stroke);
      if (speech) {
        const fo = bub.select(".bub-fo").node();
        if (fo) fo.innerHTML = `<div xmlns="http://www.w3.org/1999/xhtml" style="font-size:11px;font-style:italic;color:#1c1917;line-height:1.45;font-family:system-ui,sans-serif;overflow:hidden;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;word-break:break-word;">${speech.slice(0, 160)}</div>`;
        bub.property("_autohidden", false);
        bub.transition().duration(250).style("opacity", 1);
      } else {
        bub.property("_autohidden", true);
        bub.transition().duration(400).style("opacity", 0);
      }

      // Entity burst animation
      const flashTime = entityFlashes[d.id];
      if (flashTime && flashedRef.current[d.id] !== flashTime) {
        flashedRef.current[d.id] = flashTime;
        const burst = node.select(".entity-burst-ring");
        burst.interrupt("burst")
          .attr("r", R + 2).attr("opacity", 0.9).attr("stroke", d.color).attr("stroke-width", 2.5)
          .transition("burst").duration(1200).ease(d3.easeExpOut)
          .attr("r", R + 48).attr("opacity", 0);
      }
    });

    // Agent edges
    svg.selectAll("path.edge").each(function(d) {
      const srcRev = revealedAgents.has(d.source.id);
      const tgtRev = revealedAgents.has(d.target.id);
      const both   = srcRev && tgtRev;
      const flow   = both && agentStates[d.source.id]?.status === "done" && agentStates[d.target.id]?.status === "working";
      d3.select(this).transition().duration(400)
        .style("opacity",     both ? 1 : 0.15)
        .attr("stroke",       flow ? "#E8682A" : both ? "#cbd5e1" : "#e2e8f0")
        .attr("stroke-width", flow ? 2 : 1.5)
        .attr("stroke-dasharray", flow ? "6,3" : "none");
    });

    // Flow dots
    svg.selectAll("circle.flow-dot").each(function(d) {
      const srcDone = agentStates[d.source.id]?.status === "done";
      const tgtWork = agentStates[d.target.id]?.status === "working";
      const srcRev  = revealedAgents.has(d.source.id);
      const tgtRev  = revealedAgents.has(d.target.id);
      const active  = srcRev && tgtRev && srcDone && tgtWork;
      const color   = AGENTS.find(a => a.id === d.target.id)?.color || "#E8682A";
      const dot     = d3.select(this).attr("fill", color);
      if (active) {
        const wasActive = dot.property("_flowActive");
        dot.property("_flowActive", true).attr("opacity", 1);
        if (!wasActive) {
          const loop = () => {
            if (!dot.property("_flowActive")) return;
            dot.attr("cx", d.source.x).attr("cy", d.source.y)
              .transition().duration(900).ease(d3.easeLinear)
              .attr("cx", d.target.x).attr("cy", d.target.y).on("end", loop);
          };
          loop();
        }
      } else {
        dot.property("_flowActive", false).interrupt().attr("opacity", 0);
      }
    });

    // Entity node selection highlight
    const gENodes = gENodesRef.current;
    if (gENodes) {
      gENodes.selectAll("g.enode").each(function(d) {
        const isSel = selectedEntity?.id === d.id;
        d3.select(this).select(".enode-shape")
          .attr("fill-opacity", isSel ? 0.5 : 0.18)
          .attr("stroke-width", isSel ? 3   : 1.8);
        d3.select(this).select(".enode-ring")
          .attr("opacity", isSel ? 0.6 : 0);
      });
    }
  }, [agentStates, selectedAgent, revealedAgents, fillerTick, entityFlashes, selectedEntity]);

  function rearrange() {
    const sim = simRef.current;
    if (!sim) return;
    const el = svgRef.current;
    const W  = el?.clientWidth  || 540;
    const H  = el?.clientHeight || 480;
    const layout = computeFlowLayout(W, H);
    sim.nodes().forEach(d => {
      if (d.nodeType !== "agent") return;
      const pos = layout[d.id];
      if (pos) { d.fx = pos.x; d.fy = pos.y; }
    });
    sim.alpha(0.55).restart();
    setArranged(true);
  }

  function releaseArrange() {
    const sim = simRef.current;
    if (!sim) return;
    sim.nodes().forEach(d => {
      if (d.nodeType !== "agent") return;
      d.fx = null; d.fy = null;
    });
    sim.alpha(0.35).restart();
    setArranged(false);
  }

  return (
    <div className="graph-wrap">
      <svg ref={svgRef} className="graph-svg" width="100%" height="100%" />

      {/* Re-arrange button */}
      {arranged ? (
        <button className="graph-arrange-btn graph-arrange-btn--release" onClick={releaseArrange}>
          <span className="arrange-icon arrange-icon--release" />
          Release
        </button>
      ) : (
        <button className="graph-arrange-btn" onClick={rearrange}>
          <span className="arrange-icon" />
          Auto-arrange
        </button>
      )}

      {/* Hover tooltip for entity nodes */}
      {tooltip && (
        <div className="entity-tooltip" style={{ left: tooltip.x + 14, top: tooltip.y - 8 }}>
          <div className="et-name">{tooltip.entity.name}</div>
          <div className="et-meta">
            <span className="et-type-badge">
              {tooltip.entity.entity_type === "expo" ? "◆ Expo" : "● Company"}
            </span>
            <span className={`et-vt-badge et-vt-${tooltip.entity.vt_status || "unknown"}`}>
              {VT_LABEL[tooltip.entity.vt_status] || "UNKNOWN"}
            </span>
          </div>
          {tooltip.entity.url && (
            <div className="et-url">
              {tooltip.entity.url.replace(/^https?:\/\//, "").slice(0, 44)}
            </div>
          )}
          {tooltip.entity.expo && (
            <div className="et-expo">via expo: {tooltip.entity.expo}</div>
          )}
          {tooltip.entity.agent && tooltip.entity.agent !== "restored" && (
            <div className="et-agent">
              agent: {tooltip.entity.agent.split(" ").slice(0, 3).join(" ")}
            </div>
          )}
          <div className="et-hint">Klik untuk detail lengkap</div>
        </div>
      )}

      <div className="graph-legend">
        <div className="legend-item"><span className="leg-dot" style={{background:"#e2e8f0",opacity:0.4}} /> Standby</div>
        <div className="legend-item"><span className="leg-dot" style={{background:"#E8682A"}} /> Working</div>
        <div className="legend-item"><span className="leg-dot" style={{background:"#ecfdf5",border:"1px solid #10B981"}} /> Done</div>
        <div className="legend-item">
          <span className="leg-dot" style={{background:EXPO_COLOR,opacity:0.7,borderRadius:"2px",transform:"rotate(45deg)",display:"inline-block",width:9,height:9}} />
          {" "}Expo
        </div>
        <div className="legend-item">
          <span className="leg-dot" style={{background:VT_COLORS.safe,opacity:0.7}} />
          {" "}Company
        </div>
      </div>
      <p className="graph-hint">Drag · Scroll zoom · Klik untuk detail · Hover entity untuk info</p>
    </div>
  );
}
