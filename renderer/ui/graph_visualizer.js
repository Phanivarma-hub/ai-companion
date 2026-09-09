/**
 * 🌌 Super Brain Knowledge Graph Visualizer
 * High-performance 2D Canvas Force-Directed Simulation
 * Featuring Obsidian-style physics, zoom/pan, hover illumination, and node dragging.
 */

class GraphVisualizer {
    constructor(canvasElement, options = {}) {
        this.canvas = canvasElement;
        this.ctx = canvasElement.getContext('2d');
        this.options = Object.assign({
            onNodeClick: null,
            onNodeHover: null
        }, options);

        this.nodes = [];
        this.links = [];
        this.nodeMap = new Map();

        // Viewport Transform (Pan & Zoom)
        this.transform = {
            x: 0,
            y: 0,
            scale: 1.0
        };

        // Physics Configuration - Spacious, organic "Massive Brain" neural structure
        this.physics = {
            repulsion: 850,          // Strong Coulomb repulsion for spacious breathing room
            minRepulsionDist: 40,    // Softening core prevents 1/r^2 singularity explosions / jitter
            maxRepulsionDist: 550,   // Wide force field
            springLength: 135,       // Spacious synaptic link distance
            springStrength: 0.022,   // Soft, organic elasticity
            centerGravity: 0.005,    // Subtle central cohesion holding the neural cortex together
            damping: 0.78,           // Strong velocity absorption to settle oscillations quickly
            maxVelocity: 6.0         // Strict velocity clamp per frame preventing flinging
        };

        // Cooling Schedule (Obsidian / D3-force relaxation pattern)
        this.alpha = 1.0;            // Starts hot for rapid initial unfolding
        this.alphaTarget = 0.0;      // Cooldown target
        this.alphaDecay = 0.016;     // Settles gracefully in ~180-220 frames (~3-4s)
        this.alphaMin = 0.002;       // Freeze threshold
        this.isSleeping = false;

        // Interaction State
        this.dragNode = null;
        this.hoverNode = null;
        this.isPanning = false;
        this.panStart = { x: 0, y: 0 };
        this.mousePos = { x: -1000, y: -1000 };

        // Filtering State
        this.activeFilter = 'all';
        this.searchQuery = '';

        this.animId = null;
        this.initCanvas();
        this.bindEvents();
    }

    initCanvas() {
        this.resize();
        window.addEventListener('resize', () => this.resize());
    }

    resize() {
        const rect = this.canvas.parentElement.getBoundingClientRect();
        this.width = rect.width || window.innerWidth;
        this.height = rect.height || window.innerHeight;
        
        // High DPI canvas support
        const dpr = window.devicePixelRatio || 1;
        this.canvas.width = this.width * dpr;
        this.canvas.height = this.height * dpr;
        this.canvas.style.width = `${this.width}px`;
        this.canvas.style.height = `${this.height}px`;
        this.ctx.scale(dpr, dpr);

        if (this.nodes.length === 0) {
            this.transform.x = this.width / 2;
            this.transform.y = this.height / 2;
        }
        this.render();
    }

    setData(data) {
        if (!data || !data.nodes) return;

        this.nodeMap.clear();

        // Distribute nodes in a golden-angle phyllotaxis spiral for organic brain-like spread
        const phi = (1 + Math.sqrt(5)) / 2;
        const goldenAngle = Math.PI * 2 * (1 - 1 / phi);

        this.nodes = data.nodes.map((n, i) => {
            const angle = i * goldenAngle;
            // Spread outward proportionally to sqrt(i) to create a spacious neural cortex
            const radius = 35 + Math.sqrt(i) * 44;
            const node = {
                ...n,
                x: Math.cos(angle) * radius,
                y: Math.sin(angle) * radius,
                vx: 0,
                vy: 0,
                radius: Math.max(5, n.val || 7),
                neighbors: new Set()
            };
            this.nodeMap.set(node.id, node);
            return node;
        });

        // Resolve link source and target references
        this.links = [];
        (data.links || []).forEach(l => {
            const src = typeof l.source === 'object' ? l.source : this.nodeMap.get(l.source);
            const tgt = typeof l.target === 'object' ? l.target : this.nodeMap.get(l.target);
            if (src && tgt) {
                src.neighbors.add(tgt);
                tgt.neighbors.add(src);
                this.links.push({
                    source: src,
                    target: tgt,
                    type: l.type || 'relates',
                    strength: l.strength || 1.0,
                    color: l.color || 'rgba(148, 163, 184, 0.35)'
                });
            }
        });

        // Center view on first load with spacious zoom
        this.transform.x = this.width / 2;
        this.transform.y = this.height / 2;
        this.transform.scale = 0.75;

        // Reset cooling schedule and start simulation
        this.alpha = 1.0;
        this.isSleeping = false;
        this.startSimulation();
    }

    reheat(alpha = 0.22) {
        this.alpha = Math.max(this.alpha, alpha);
        this.isSleeping = false;
        if (!this.animId) {
            this.startSimulation();
        }
    }

    startSimulation() {
        if (this.animId) cancelAnimationFrame(this.animId);
        const tick = () => {
            const isMoving = this.updatePhysics();
            this.render();

            // When physics has settled to a stop and no active user drag/pan, stop RAF to save 100% idle CPU
            if (!isMoving && !this.dragNode && !this.isPanning) {
                this.animId = null;
                return;
            }
            this.animId = requestAnimationFrame(tick);
        };
        this.animId = requestAnimationFrame(tick);
    }

    stopSimulation() {
        if (this.animId) {
            cancelAnimationFrame(this.animId);
            this.animId = null;
        }
        this.isSleeping = true;
    }

    updatePhysics() {
        if (this.alpha < this.alphaMin) {
            this.alpha = 0;
            this.isSleeping = true;
            return false; // Settled / Frozen in place
        }

        const nodes = this.nodes;
        const links = this.links;
        const p = this.physics;
        const currentAlpha = this.alpha;

        // 1. Repulsion force between all pairs (Softened Coulomb's Law)
        for (let i = 0; i < nodes.length; i++) {
            const na = nodes[i];
            for (let j = i + 1; j < nodes.length; j++) {
                const nb = nodes[j];
                let dx = nb.x - na.x;
                let dy = nb.y - na.y;
                let distSq = dx * dx + dy * dy || 1;
                let dist = Math.sqrt(distSq);

                if (dist < p.maxRepulsionDist) {
                    if (dist === 0) {
                        dx = (Math.random() - 0.5) * 2;
                        dy = (Math.random() - 0.5) * 2;
                        dist = Math.sqrt(dx * dx + dy * dy) || 1;
                    }

                    // Soften distance so force never approaches infinity (eliminates singularities & explosive kicks)
                    const softDist = Math.max(dist, p.minRepulsionDist);
                    const force = ((p.repulsion * 15) / (softDist * softDist)) * currentAlpha;
                    const fx = (dx / dist) * force;
                    const fy = (dy / dist) * force;

                    if (na !== this.dragNode) { na.vx -= fx; na.vy -= fy; }
                    if (nb !== this.dragNode) { nb.vx += fx; nb.vy += fy; }
                }

                // Collision resolution (gentle displacement + velocity damping)
                const rA = na.radius || 7;
                const rB = nb.radius || 7;
                const minDist = rA + rB + 10;
                if (dist < minDist && dist > 0) {
                    const overlap = (minDist - dist) * 0.25 * currentAlpha;
                    const ox = (dx / dist) * overlap;
                    const oy = (dy / dist) * overlap;
                    if (na !== this.dragNode) {
                        na.x -= ox;
                        na.y -= oy;
                        na.vx *= 0.7; // Damp collision bounce to prevent ping-pong oscillation
                        na.vy *= 0.7;
                    }
                    if (nb !== this.dragNode) {
                        nb.x += ox;
                        nb.y += oy;
                        nb.vx *= 0.7;
                        nb.vy *= 0.7;
                    }
                }
            }
        }

        // 2. Spring Attraction along links (Hooke's Law)
        for (let i = 0; i < links.length; i++) {
            const link = links[i];
            const na = link.source;
            const nb = link.target;
            let dx = nb.x - na.x;
            let dy = nb.y - na.y;
            let dist = Math.sqrt(dx * dx + dy * dy) || 1;

            const displacement = dist - p.springLength;
            const force = displacement * p.springStrength * Math.min(1.5, link.strength || 1.0) * currentAlpha;
            const fx = (dx / dist) * force;
            const fy = (dy / dist) * force;

            if (na !== this.dragNode) { na.vx += fx; na.vy += fy; }
            if (nb !== this.dragNode) { nb.vx += fx; nb.vy += fy; }
        }

        // 3. Centering Gravity, Velocity Clamping & Position Integration
        for (let i = 0; i < nodes.length; i++) {
            const n = nodes[i];
            if (n === this.dragNode) continue;

            // Subtle centering gravity
            n.vx -= n.x * p.centerGravity * currentAlpha;
            n.vy -= n.y * p.centerGravity * currentAlpha;

            // Velocity damping
            n.vx *= p.damping;
            n.vy *= p.damping;

            // Strict velocity clamping to prevent runaway slingshot velocities
            const speed = Math.hypot(n.vx, n.vy);
            if (speed > p.maxVelocity) {
                n.vx = (n.vx / speed) * p.maxVelocity;
                n.vy = (n.vy / speed) * p.maxVelocity;
            }

            // Position update
            n.x += n.vx;
            n.y += n.vy;
        }

        // Smooth exponential alpha decay towards resting freeze
        this.alpha += (this.alphaTarget - this.alpha) * this.alphaDecay;
        return true;
    }

    render() {
        const ctx = this.ctx;
        ctx.clearRect(0, 0, this.width, this.height);

        ctx.save();
        // Apply viewport transformations
        ctx.translate(this.transform.x, this.transform.y);
        ctx.scale(this.transform.scale, this.transform.scale);

        const hover = this.hoverNode;
        const search = this.searchQuery.trim().toLowerCase();

        // -------------------------------------------------------------
        // Draw Links
        // -------------------------------------------------------------
        for (let i = 0; i < this.links.length; i++) {
            const link = this.links[i];
            const na = link.source;
            const nb = link.target;

            let alpha = 0.25;
            let lineWidth = 1;

            const isConnectedToHover = hover && (na === hover || nb === hover);
            if (hover) {
                alpha = isConnectedToHover ? 0.8 : 0.04;
                lineWidth = isConnectedToHover ? 2 : 0.7;
            }

            ctx.beginPath();
            ctx.moveTo(na.x, na.y);
            ctx.lineTo(nb.x, nb.y);

            if (isConnectedToHover) {
                ctx.strokeStyle = 'rgba(192, 132, 252, 0.85)';
            } else if (link.type === 'semantic_similarity') {
                ctx.strokeStyle = `rgba(129, 140, 248, ${alpha * 0.9})`;
            } else {
                ctx.strokeStyle = `rgba(148, 163, 184, ${alpha})`;
            }
            ctx.lineWidth = lineWidth;
            ctx.stroke();
        }

        // -------------------------------------------------------------
        // Draw Nodes
        // -------------------------------------------------------------
        for (let i = 0; i < this.nodes.length; i++) {
            const n = this.nodes[i];
            
            // Check filters
            const matchesFilter = (this.activeFilter === 'all') ||
                                  (this.activeFilter === 'projects' && n.subType === 'project') ||
                                  (this.activeFilter === n.group);

            const matchesSearch = !search || n.label.toLowerCase().includes(search) ||
                                  (n.description && n.description.toLowerCase().includes(search));

            let opacity = 1.0;
            if (!matchesFilter || !matchesSearch) {
                opacity = 0.15;
            } else if (hover) {
                const isNeighbor = hover === n || hover.neighbors.has(n);
                opacity = isNeighbor ? 1.0 : 0.12;
            }

            ctx.save();
            ctx.globalAlpha = opacity;

            // Outer Ambient Glow for important/hovered nodes
            if (hover === n || n.group === 'note' || (n.subType === 'project' && opacity > 0.5)) {
                ctx.beginPath();
                ctx.arc(n.x, n.y, n.radius * 2.2, 0, Math.PI * 2);
                ctx.fillStyle = n.color;
                ctx.globalAlpha = opacity * 0.25;
                ctx.fill();
                ctx.globalAlpha = opacity;
            }

            // Main Node Circle
            ctx.beginPath();
            ctx.arc(n.x, n.y, n.radius, 0, Math.PI * 2);
            ctx.fillStyle = n.color || '#94A3B8';
            ctx.fill();

            // Border highlight
            ctx.lineWidth = hover === n ? 2.5 : 1.2;
            ctx.strokeStyle = hover === n ? '#FFFFFF' : 'rgba(255, 255, 255, 0.4)';
            ctx.stroke();

            // Node Label
            const showLabel = this.transform.scale > 0.7 || hover === n || (hover && hover.neighbors.has(n)) || n.val > 10;
            if (showLabel && opacity > 0.3) {
                ctx.font = `${Math.max(9, Math.min(13, n.radius + 3))}px 'Space Grotesk', -apple-system, sans-serif`;
                ctx.fillStyle = hover === n ? '#FFFFFF' : 'rgba(241, 245, 249, 0.9)';
                ctx.textAlign = 'center';
                ctx.textBaseline = 'top';
                ctx.fillText(n.label, n.x, n.y + n.radius + 4);
            }

            ctx.restore();
        }

        ctx.restore();
    }

    // Coordinate conversion
    screenToWorld(sx, sy) {
        return {
            x: (sx - this.transform.x) / this.transform.scale,
            y: (sy - this.transform.y) / this.transform.scale
        };
    }

    findNodeAt(wx, wy) {
        for (let i = this.nodes.length - 1; i >= 0; i--) {
            const n = this.nodes[i];
            const dx = wx - n.x;
            const dy = wy - n.y;
            const hitRadius = Math.max(n.radius + 6, 12);
            if (dx * dx + dy * dy <= hitRadius * hitRadius) {
                return n;
            }
        }
        return null;
    }

    bindEvents() {
        const c = this.canvas;

        // Pointer / Mouse Down
        c.addEventListener('mousedown', (e) => {
            const rect = c.getBoundingClientRect();
            const sx = e.clientX - rect.left;
            const sy = e.clientY - rect.top;
            const world = this.screenToWorld(sx, sy);

            const hit = this.findNodeAt(world.x, world.y);
            if (hit) {
                this.dragNode = hit;
                hit.vx = 0;
                hit.vy = 0;
                this.reheat(0.18);
            } else {
                this.isPanning = true;
                this.panStart = { x: sx - this.transform.x, y: sy - this.transform.y };
            }
        });

        // Pointer / Mouse Move
        window.addEventListener('mousemove', (e) => {
            const rect = c.getBoundingClientRect();
            const sx = e.clientX - rect.left;
            const sy = e.clientY - rect.top;
            this.mousePos = { x: sx, y: sy };
            const world = this.screenToWorld(sx, sy);

            if (this.dragNode) {
                this.dragNode.x = world.x;
                this.dragNode.y = world.y;
                this.dragNode.vx = 0;
                this.dragNode.vy = 0;
                c.style.cursor = 'grabbing';
                this.reheat(0.14);
            } else if (this.isPanning) {
                this.transform.x = sx - this.panStart.x;
                this.transform.y = sy - this.panStart.y;
                c.style.cursor = 'move';
                this.render();
            } else {
                const hit = this.findNodeAt(world.x, world.y);
                if (hit !== this.hoverNode) {
                    this.hoverNode = hit;
                    if (this.options.onNodeHover) {
                        this.options.onNodeHover(hit);
                    }
                    this.render();
                }
                c.style.cursor = hit ? 'pointer' : 'default';
            }
        });

        // Mouse Up
        window.addEventListener('mouseup', (e) => {
            if (this.dragNode) {
                this.dragNode.vx = 0;
                this.dragNode.vy = 0;
                const rect = c.getBoundingClientRect();
                const sx = e.clientX - rect.left;
                const sy = e.clientY - rect.top;
                const world = this.screenToWorld(sx, sy);
                const hit = this.findNodeAt(world.x, world.y);

                if (hit === this.dragNode && this.options.onNodeClick) {
                    this.options.onNodeClick(hit);
                }
                this.dragNode = null;
            }
            this.isPanning = false;
            c.style.cursor = 'default';
        });

        // Mouse Wheel Zoom (Centered on cursor)
        c.addEventListener('wheel', (e) => {
            e.preventDefault();
            const rect = c.getBoundingClientRect();
            const sx = e.clientX - rect.left;
            const sy = e.clientY - rect.top;

            const zoomFactor = e.deltaY < 0 ? 1.12 : 0.88;
            const newScale = Math.max(0.15, Math.min(4.5, this.transform.scale * zoomFactor));

            // Adjust translation so zoom anchors at mouse position
            this.transform.x = sx - (sx - this.transform.x) * (newScale / this.transform.scale);
            this.transform.y = sy - (sy - this.transform.y) * (newScale / this.transform.scale);
            this.transform.scale = newScale;
            this.render();
        }, { passive: false });
    }

    setCategoryFilter(category) {
        this.activeFilter = category;
        this.render();
    }

    setSearchQuery(query) {
        this.searchQuery = query;
        this.render();
    }

    zoomIn() {
        this.transform.scale = Math.min(4.5, this.transform.scale * 1.25);
        this.render();
    }

    zoomOut() {
        this.transform.scale = Math.max(0.15, this.transform.scale * 0.8);
        this.render();
    }

    resetView() {
        this.transform.x = this.width / 2;
        this.transform.y = this.height / 2;
        this.transform.scale = 0.75;
        this.render();
    }
}

window.GraphVisualizer = GraphVisualizer;
