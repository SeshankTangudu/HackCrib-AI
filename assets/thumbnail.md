# HackCrib AI — GitHub Repository Thumbnail Specification

## Purpose
This document defines the visual specification for the project's GitHub repository social preview image (Open Graph image) and any banner image used in the README or submission.

---

## Image Prompt — GitHub Repository Thumbnail

**Dimensions**: 1280 × 640 px (16:9)
**Style**: Dark-mode, professional, modern tech/AI aesthetic

---

### Full Generation Prompt

```
A professional dark-themed GitHub repository thumbnail for a project called "HackCrib AI".
Design specs:
- Background: Very dark navy/charcoal gradient (#0d1117 to #161b22), subtle hexagonal mesh pattern overlay at 5% opacity
- Top-left corner: Google "G" multicolor logo (4285F4 / 34A853 / EA4335 / FBBC05) followed by "ADK" in white bold sans-serif
- Center-left: Large bold white text "HackCrib AI" in Inter or Outfit font, 72pt
- Below title: Subtitle text "AI-Powered Hackathon Planning · 6 Specialized Agents · Human-in-the-Loop" in medium gray (#8b949e), 24pt
- Right side: A glowing node-graph visualization showing 6 interconnected circular nodes in blue/purple gradients, connected by animated-looking lines with small arrows indicating data flow. Node labels (small white text): "Mentor", "Orchestrator", "Tech Advisor", "Sprint Planner", "Intel Agent", "Docs Agent"
- A green pulsing "HITL" badge on one of the graph edges, labeled "Human Approval"
- Bottom bar: Thin gradient line (blue #4285F4 → purple #9C27B0 → green #34A853)
- Bottom-right: "Built with Google ADK 2.x + Gemini 2.5 Flash" in small gray text
- Overall vibe: Publication-quality, hackathon winner aesthetic, similar to Vercel or Linear's dark marketing visuals
- No clip art, no stock photos, no people
```

---

## Image Prompt — Alternative Minimal Variant

```
Minimalist dark-mode thumbnail for "HackCrib AI".
Black background (#0a0a0a). Large centered white gradient text "HackCrib AI" (gradient: #4285F4 → #9C27B0).
Below: six small glowing dots in a horizontal row, each a different color (Google brand: blue, red, yellow, green, plus purple and cyan), connected by thin glowing lines.
Bottom: "Multi-Agent Hackathon Planning · Google ADK" in gray.
Clean, premium, minimal.
```

---

## Usage

Once generated, save the image as:

```
assets/thumbnail.png       ← main 1280×640 thumbnail
assets/thumbnail_dark.png  ← dark variant (if applicable)
```

Add to README.md by replacing the comment block at the top:
```markdown
<img src="assets/thumbnail.png" alt="HackCrib AI — Multi-Agent Hackathon Planning" width="100%"/>
```

And set as the GitHub repository social preview image:
**Settings → Social preview → Upload image → select `assets/thumbnail.png`**
