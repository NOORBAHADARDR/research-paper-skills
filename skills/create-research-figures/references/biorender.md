# BioRender and pathway illustrations

## Choose the right route

Identify the illustration's subject, intended reader, evidence and destination. Use the host's connected BioRender tools for existing figures, scientific templates and requested biological illustrations where available and authorised. Follow the live tool schemas. The skill carries no credentials and makes no network calls of its own.

- A template search is useful for layout ideas. A template cannot establish a scientific claim. Keep published references separate from design credits.
- In illustration briefs, exclude visible figure titles, panel titles, subtitles and heading banners unless the journal explicitly requires them. Specify standalone panel letters and necessary scientific labels. Inspect template text and the returned preview for added headings. If a saved draft needs a further revision, respect the revision instructions below.
- For a numerical plot or PRISMA counts, generate positions and labels from the source data. In a mixed panel, keep the illustration and quantitative artwork separate until assembly.
- For a confidential draft, use only public concepts or authorised inputs in a connected service. Avoid private names, patient data, full manuscripts, unpublished sequences and raw study files. Keep private image links and session identifiers out of public output.
- Check the target's AI and image policy before requesting a generated panel for publication. If generative art is disallowed, use a permitted manual layout, author-provided artwork or a reproducible data display. If rules are unclear, state what remains to be verified. Never pass off generated material as observed data.
- When the connector is unavailable, say so. Provide a local editable schematic when appropriate and a concise build brief for BioRender. If a specific BioRender file is essential, identify the missing access or export. Never fabricate an editor URL or claim a local drawing is a BioRender asset.

## Use the connected tools

The names below are action names. Some hosts add a connector prefix or use hyphens.

1. **Find a starting point.** Use `search_biorender` with a subject query and a fresh `analytics.searchSessionId` for each search session. Reuse it for refinements. Set `sources` to `["templates"]` for public examples, `["files"]` for the author's own or shared work, or both for a request covering both. If a subject is missing, ask for it unless generic layout browsing was requested. Report unavailable sources. Use the returned titles, detail links and identifiers. For search-only requests, stop here.
2. **Draft.** For a requested new illustration, call `ask_leo_to_draft_a_figure` with a short prompt. Include subject, layout, compartments, allowed connections, reading order, exact terms, uncertainty marks and exclusions. If authorised, supply one matching `canvasContext` using the returned template ID, figure ID or approved image. Submitting creates a draft job. Retain both job ID and session ID.
3. **Retrieve.** Call `check_on_leos_draft` with the job ID about every 30 seconds while pending, enhancing or processing. On failure or content moderation error, stop and report the error. On completion call `get_leos_figure` with the session ID. Retrieval finalises generation and can save a new figure. Show the returned image and share the editor link in `figure.url` when present. If missing, describe exactly what was returned. Do not start duplicate jobs to recover a link.
4. **Revise only at the user's request.** For changes to an existing Leo draft, use `revise_leos_figure` with its session ID and the requested changes. Follow the new job through the same retrieval steps. Retrieval can add a slide to the existing figure. Record any additional concerns in a note for the author.
5. **Inspect.** Compare the returned image against the source and the brief. Verify spelling, orientation, compartment boundaries, molecule identities and each arrowhead. Flag incorrect or unverified details before use. Keep the editable project and the publication export distinct.

## Draw a defensible molecular or mechanistic diagram

Build a short evidence table before drawing a complex mechanism.

Treat a template as a layout suggestion. Before reusing its composition, remove example identities, compartments, interactions and arrow directions from the proposed science. Reintroduce each only when supported. A list of participants can support a labelled inventory. It cannot establish their sequence, location, binding or activation. When only membership is known, use an unconnected group and say which links remain unknown. Preserve distinguishing suffixes when abbreviating labels and check for accidental collisions.

| Entity or link | Context | Evidence and location | Visual encoding |
| --- | --- | --- | --- |
| Source and target, with states | Species, compartment, condition and timing if supported | Observation, established interpretation, hypothesis or conflict | Label, direction, line ending and uncertainty convention |

Use source nomenclature for genes, proteins, isoforms and modifications. Confirm symbol case, italics and species conventions. Do not collapse different states into a single entity if that changes the claim. Represent localisation separately from activity. A change in abundance alone cannot establish activation. Never infer a binding site, stoichiometry, molecular structure, scale or compartment from visual resemblance.

Define a legend for the figure. A labelled arrow may indicate transport or conversion, a blunt end may indicate inhibition, and an undirected link may indicate association. Distinguish direct interaction from indirect regulation. Use an explicit uncertainty label in addition to dashing. Keep literature-supported context distinct from the author's observations. When studies conflict, use parallel alternatives and identify their contexts. Preserve unknown steps as unknown.

**Example brief for a fictional diagram**  
“Draw a two-compartment schematic with a membrane between them. Place A and B together in the left compartment. Show the measured association with an undirected line. Put C on the right. Label the proposed connection from B to C as hypothetical with a dashed arrow. Do not add intermediates or quantitative values.”

## Publication handoff

Record asset origins, edits, credit wording, figure version and tool use. Follow [BioRender's publication guidance](https://help.biorender.com/hc/en-gb/articles/28577290921117-Publishing-BioRender-figures-in-a-journal-What-you-need-to-know) for the export, figure-specific licence and attribution. Retain the generated citation and URL exactly when available. Verify plan rights and the journal's current requirements before claiming the figure can be published. [BioRender's AI guidance](https://help.biorender.com/hc/en-gb/articles/40238740191517-Publishing-with-BioRender-AI) addresses disclosure. Publisher acceptance is a separate decision.
