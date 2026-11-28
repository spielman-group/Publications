# Spielman group publications

The public bibliography is [PaperPipeline.bib](PaperPipeline.bib). Published-paper PDFs are distributed through [GitHub Releases](https://github.com/spielman-group/Publications/releases); they are not stored in Git history. [catalog.json](catalog.json) lists the verified download URLs, file sizes, and SHA-256 checksums by citation key.

The bibliography includes published work and public preprints. PDFs are hosted only after publication. DOI and arXiv references remain unchanged. Nonpublic works, local file aliases, private annotations, credentials, and workflow state are excluded from this public repository. PaperPipeline's local bibliography remains authoritative.

## Maintenance

Use Python 3.11 or later and install `requirements.txt` in a virtual environment. GitHub CLI (`gh`) provides authentication. Follow PaperPipeline's `workflows/publications_archive.md` before uploading a verified published PDF with `tools/upload_pdf.py`. The helper verifies GitHub's SHA-256 digest and downloads the public asset to compare its bytes against the local source. Existing assets are never overwritten; corrections use a new version tag. Run uploads serially because they update the shared catalog.

Regenerate `PaperPipeline.bib` with `tools/export_bibliography.py`, passing the local authoritative bibliography and workflow-state file as inputs. Neither private input is copied into this repository. Review and commit only the bibliography, catalog, and intended public documentation or scripts.

Publication PDFs retain their existing copyright and licensing terms; this archive does not relicense them. Source files and independent local backups remain with the research group.
