/**
 * EntityGraph — D3 force-directed graph of discovered entities.
 * Nodes added incrementally WITHOUT resetting the simulation.
 *
 * Node shapes:
 *   expo    → diamond (rotated square)
 *   company → circle, colored by VT status
 */
import { useEffect, useRef } from "react";
import * as d3 from "d3";

const VT_COLORS = {
  safe:       "#22c55e",
  suspicious: "#f59e0b",
  malicious:  "#ef4444",
  unknown:    "#64748b",
};

const EXPO_COLOR  = "#6366f1";
const R_COMPANY   = 13;
const R_EXPO      = 15;

function nodeColor(entity) {
  if (entity.entity_type === "expo") return EXPO_COLOR;
  return VT_COLORS[entity.vt_status] || VT_COLORS.unknown;
}

export default function EntityGraph({ entities, selectedEntity, onSelectEntity }) {
  const svgRef      = useRef(null);
  const simRef      = useRef(null);
  const gNodesRef   = useRef(null);   // g for node groups
  const gLinksRef   = useRef(null);   // g for edge lines
  const selectCbRef = useRef(onSelectEntity);

  // Keep callback ref fresh to avoid stale closure in D3 handlers
  useEffect(() => { selectCbRef.current = onSelectEntity; }, [onSelectEntity]);

  // ── Init simulation once ──────────────────────────────────────────────────
  useEffect(() => {
    const el = svgRef.current;
    if (!el) return;

    const W = el.clientWidth  || 600;
    const H = el.clientHeight || 230;

    const svg = d3.select(el);
    svg.selectAll("*").remove();

    svg.call(
      d3.zoom().scaleExtent([0.25, 4])
        .on("zoom", e => svg.select("g.eg-root").attr("transform", e.transform))
    );

    const root   = svg.append("g").attr("class", "eg-root");
    const gLinks = root.append("g").attr("class", "eg-links");
    const gNodes = root.append("g").attr("class", "eg-nodes");

    gLinksRef.current = gLinks;
    gNodesRef.current = gNodes;

    const sim = d3.forceSimulation([])
      .force("charge",  d3.forceManyBody().strength(-90))
      .force("center",  d3.forceCenter(W / 2, H / 2))
      .force("collide", d3.forceCollide(R_EXPO + 12))
      .alphaDecay(0.025);

    simRef.current = sim;

    sim.on("tick", () => {
      gNodes.selectAll("g.egnode")
        .attr("transform", d => `translate(${Math.round(d.x)},${Math.round(d.y)})`);
      gLinks.selectAll("line.eglink")
        .attr("x1", d => d.source.x).attr("y1", d => d.source.y)
        .attr("x2", d => d.target.x).attr("y2", d => d.target.y);
    });

    return () => sim.stop();
  }, []);

  // ── Update nodes/links when entities array changes ────────────────────────
  useEffect(() => {
    const sim    = simRef.current;
    const gNodes = gNodesRef.current;
    const gLinks = gLinksRef.current;
    if (!sim || !gNodes || !gLinks) return;

    const existing    = sim.nodes();
    const existingIds = new Set(existing.map(n => n.id));

    // Check for VT status updates on existing nodes
    let hasUpdates = false;
    existing.forEach(d => {
      const fresh = entities.find(e => e.id === d.id);
      if (fresh && fresh.vt_status !== d.vt_status) {
        d.vt_status = fresh.vt_status;
        hasUpdates = true;
      }
    });

    if (hasUpdates) {
      gNodes.selectAll("g.egnode").each(function(d) {
        d3.select(this).select(".egnode-shape")
          .attr("fill",   nodeColor(d))
          .attr("stroke", nodeColor(d));
        d3.select(this).select(".egnode-label")
          .attr("fill", nodeColor(d));
      });
    }

    // Filter new entities that aren't in the simulation yet
    const newEntities = entities.filter(e => !existingIds.has(e.id));
    if (newEntities.length === 0) return;

    // Scatter new nodes near center
    const el = svgRef.current;
    const W  = el?.clientWidth  || 600;
    const H  = el?.clientHeight || 230;
    newEntities.forEach(e => {
      e.x = W / 2 + (Math.random() - 0.5) * 200;
      e.y = H / 2 + (Math.random() - 0.5) * 120;
    });

    const allNodes = [...existing, ...newEntities];
    sim.nodes(allNodes);

    // Rebuild expo→company links
    const nodeById = Object.fromEntries(allNodes.map(n => [n.id, n]));
    const links = allNodes
      .filter(n => n.entity_type === "company" && n.expo)
      .map(n => {
        const expoNode = allNodes.find(
          e => e.entity_type === "expo" && e.name === n.expo
        );
        return expoNode ? { source: n, target: expoNode } : null;
      })
      .filter(Boolean);

    sim.force("link", links.length > 0
      ? d3.forceLink(links).id(d => d.id).distance(55).strength(0.25)
      : null
    );

    // Render links
    gLinks.selectAll("line.eglink")
      .data(links, d => `${d.source.id}-${d.target.id}`)
      .join("line")
      .attr("class", "eglink")
      .attr("stroke", "#e2e8f0")
      .attr("stroke-width", 1)
      .attr("opacity", 0.6);

    // Render node groups (enter only — existing nodes keep their positions)
    gNodes.selectAll("g.egnode")
      .data(allNodes, d => d.id)
      .join(
        enter => {
          const ng = enter.append("g")
            .attr("class", "egnode")
            .style("cursor", "pointer")
            .style("opacity", 0)
            .on("click", (_, d) => selectCbRef.current(d));

          ng.each(function(d) {
            const nd  = d3.select(this);
            const col = nodeColor(d);

            if (d.entity_type === "expo") {
              // Diamond shape
              nd.append("path")
                .attr("class", "egnode-shape")
                .attr("d", `M0,${-R_EXPO} L${R_EXPO},0 L0,${R_EXPO} L${-R_EXPO},0 Z`)
                .attr("fill",         col)
                .attr("fill-opacity", 0.18)
                .attr("stroke",       col)
                .attr("stroke-width", 1.5);
            } else {
              // Circle
              nd.append("circle")
                .attr("class", "egnode-shape")
                .attr("r",            R_COMPANY)
                .attr("fill",         col)
                .attr("fill-opacity", 0.18)
                .attr("stroke",       col)
                .attr("stroke-width", 1.5);
            }

            // Label (short)
            nd.append("text")
              .attr("class", "egnode-label")
              .attr("text-anchor",       "middle")
              .attr("dominant-baseline", "middle")
              .attr("font-size", 7)
              .attr("font-weight", "600")
              .attr("fill", col)
              .attr("pointer-events", "none")
              .attr("y", d.entity_type === "expo" ? R_EXPO + 10 : R_COMPANY + 10)
              .text(d.name.length > 14 ? d.name.slice(0, 12) + "…" : d.name);
          });

          // Fade in
          ng.transition().duration(600).style("opacity", 1);
          return ng;
        },
        update => update,
        exit   => exit.transition().duration(250).style("opacity", 0).remove()
      );

    sim.alpha(0.4).restart();
  }, [entities]);

  // ── Selection highlight ───────────────────────────────────────────────────
  useEffect(() => {
    const gNodes = gNodesRef.current;
    if (!gNodes) return;
    gNodes.selectAll("g.egnode").each(function(d) {
      const isSel = selectedEntity?.id === d.id;
      d3.select(this).select(".egnode-shape")
        .attr("fill-opacity",  isSel ? 0.45 : 0.18)
        .attr("stroke-width",  isSel ? 3    : 1.5);
    });
  }, [selectedEntity]);

  return (
    <svg
      ref={svgRef}
      width="100%"
      height="100%"
      style={{ display: "block", background: "transparent" }}
    />
  );
}
