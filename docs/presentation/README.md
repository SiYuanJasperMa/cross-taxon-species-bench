# Presentation

Editable PowerPoint: **cross-taxon-species-presentation.pptx**.

The baseline-centered main talk has 14 English slides, planned for about 12 minutes, followed by two backup slides. Chinese speaker notes are embedded in PowerPoint and provided in speaker-notes.md. presentation-preview.pdf and previews/ are visual previews generated from the same layout; they are not a PowerPoint-engine export. Text and diagram elements remain editable in PPTX; photographic and scientific figure panels are images.

All numbers come from the completed frozen 9,600-outcome cohort. No model calls or scoring rules are changed when rebuilding these slides. Commons photographs are task illustrations, not original benchmark inputs. Credits appear on the last slide and in ../../assets/illustrations/credits.json; source licences apply to photographs and adapted visuals.

Rebuild with Python 3.11, python-pptx==1.0.2, qrcode==8.2, Pillow and PyMuPDF: `python -m src.presentation`. The presentation build uses an isolated .venv-presentation; experiment dependencies are unchanged.
