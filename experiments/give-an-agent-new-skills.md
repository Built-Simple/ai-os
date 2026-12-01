# Give an agent new skills

Things we tried and what happened. [All groups](README.md)

## Add ready-made skill files to a coding agent after checking them

**Partly worked** (2026-10). Tool: Three.js skills (CloudAI-X/threejs-skills) for Claude Code. Cost: free.

The audit was clean: text files only, nothing that runs. The check against the official migration guide found old advice in them (uv2 for uv1, PostProcessing for RenderPipeline, RGBELoader for HDRLoader). The agent was refused when it tried to copy them into place, and stopped there. With the owner's approval they were put in the same day.

Why, or good to know: The skills said they were checked against r160 and up; three.js was at r187.

## Add animation skill files to a coding agent after reading them

**Worked** (2026-10). Tool: GSAP and LottieFiles motion-design skills for Claude Code. Cost: free.

Read file by file: text only, nothing that runs, nothing fetched. Copied by hand; the install command in the README was not run. Whether the animation got better was not measured.

Why: reason not recorded.
