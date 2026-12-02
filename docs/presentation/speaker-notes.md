# Presentation speaker notes

Main talk: 13.0 minutes; Q&A: 2.0 minutes. The contribution page is grader-only.

The PPTX contains the same polished English script in PowerPoint speaker view. Slides 1–14 form the talk; slide 15 is Q&A; slide 16 is for the grader only.

## 1. Cross-Taxon Species Identification

Suggested time: 35s

Good afternoon. We are Siyuan Ma, Yiru Wang, and Yaohui Han. Our project asks how closely general-purpose vision-language models approach an existing biological-vision baseline when identifying species from photographs. We use BioCLIP as that fixed baseline, rather than introducing or training a new recognition model. The benchmark contains 300 original iNaturalist validation photographs, and the completed study has 9,600 recorded outcomes. I will first explain the biological question and the controlled comparison, then discuss the main results, the factors that change them, and our next steps.

## 2. How close do VLMs come to a specialist baseline?

Suggested time: 55s

Species names are useful scientific information. They support biodiversity monitoring, ecological surveys, and the organization of biological observations. Recognizing a broad category such as bird is often easier than retrieving an exact species name. A general-purpose model might offer a convenient natural-language interface, but convenience does not establish recognition quality. Our scientific question is therefore: given the same organism photographs and candidate names, how does a VLM compare with a specialized, pretrained biological encoder? The sparrow photograph illustrates the task, and the highlighted choice shows the expected species. It is a licensed illustration, not a newly scored benchmark input. Free naming and candidate selection will later help explain the comparison.

## 3. A frozen, balanced 300-photo subset

Suggested time: 55s

Our source is the official iNaturalist 2017 validation split. We construct a fixed subset with ten biological groups, six species per group, and five photographs per species. That gives 60 species and 300 photographs, with 30 images in every group. Species are selected under a deterministic eligibility rule, and photographs use a fixed random seed. We also require different credited photographers within each species, although the source does not provide observation IDs. The identities, labels, and question variants are frozen, and no image is removed because a model answers incorrectly. This balance makes group comparisons easy to interpret, but it remains a small convenience sample rather than a representative sample of all biodiversity.

## 4. BioCLIP is our principal fixed baseline

Suggested time: 65s

BioCLIP is our principal baseline. It is an existing image-text encoder trained for biological recognition, and we use its released ViT-B/16 weights without fine-tuning. The method has four steps. First, encode the photograph. Second, encode each candidate scientific name with a fixed photo-of-name template. Third, compare the image and text vectors using cosine similarity. Finally, return the letter of the highest-scoring candidate. This is a non-generative prediction rule, so it does not rely on an autoregressive language model to compose the answer. Our primary condition has four candidates on the same 300 photographs. BioCLIP retains its standard 224-pixel preprocessing; VLMs receive an 800-pixel image. We disclose that difference because this is a comparison of complete tested interfaces.

## 5. Five VLMs are the systems under evaluation

Suggested time: 55s

The systems under evaluation are GPT-6.1-Sol, GPT-5.6-Sol, DeepSeek-V4.1-Flash, GLM-5.4, and Seed-2.1-Pro. These names identify the TRAEX catalog routes available to us; they are not a claim that proprietary weights or deployments are immutable. Every VLM receives one image and one question, independently of its other tasks. We remove EXIF metadata and supply neither source filenames, locations, dates, nor hidden answer mappings. Shared settings include low reasoning effort, a nominal 2,048-output-token request limit, and two workers per model. Raw replies and input hashes are archived. Incorrect scientific answers are retained, and infrastructure recovery is kept separate from selecting a better answer.

## 6. Primary result: VLMs measured against BioCLIP

Suggested time: 85s

This is the primary result. BioCLIP correctly identifies 269 of the 300 four-choice cases, or 89.7 percent. Every VLM has a lower observed score, ranging from 76.7 to 88.3 percent. Seed has the highest observed VLM score, with 265 correct cases. The difference is four cases out of 300, or 1.3 percentage points. We calculate that difference from the counts before rounding the displayed accuracies. The paired 95-percent interval for Seed minus BioCLIP runs from minus 7.3 to plus 4.0 points and includes zero. We therefore describe Seed as close to the baseline in this sample, without claiming superiority or a reliable separation. GPT-6.1 is 7.3 points below the baseline. The other differences are 8.7, 11.7, and 13.0 points. These results anchor the evaluation to an existing biological recognition tool, while remaining conditional on the selected photographs, preprocessing, and scoring interface.

## 7. Supporting analyses explain the primary comparison

Suggested time: 55s

The remaining conditions explain how the tested interface changes performance. Every photograph generates four species tasks: free naming and two-, four-, and eight-choice selection. The candidate sets are nested, so the two-choice names remain present in the four-choice set, and those names remain in the eight-choice set. Correct positions are randomized and balanced. We separately select 100 photographs, balanced across groups, and ask independent four-choice questions at species, genus, family, and order. The first experiment has 1,200 tasks per system; the rank experiment adds 400. Six systems therefore produce 9,600 outcomes. Matching photographs keeps the comparison from being driven by different image sets.

## 8. Supporting result: response-format sensitivity

Suggested time: 65s

Candidate information changes observed accuracy substantially. Across the five VLMs, free-name accuracy ranges from 43.0 to 67.7 percent, while four-choice accuracy ranges from 76.7 to 88.3 percent. GPT-6.1 rises from 50.3 to 82.3 percent, and DeepSeek from 43.0 to 78.0 percent. These are within-model differences between task formats, not improvements over BioCLIP. Candidate names both constrain the answer vocabulary and reveal a taxonomic neighborhood, so the gain does not isolate visual discrimination alone. Increasing from four to eight choices lowers every observed score, although some paired intervals include zero. BioCLIP's free-name result also needs separate interpretation: it retrieves from a fixed species-name pool, while VLM naming is unrestricted generation.

## 9. Overall scores hide group-specific behavior

Suggested time: 60s

The group breakdown shows why one overall number is incomplete. GPT-6.1 scores 100 percent on the selected bird photographs but 56.7 percent on the amphibian photographs. Seed scores 90.0 and 83.3 percent on those same groups. Thus, the pattern differs between models, even when the images and candidate construction are shared. Each heat-map cell represents only 30 photographs from six species. We cannot infer that an entire biological group is universally easy or difficult. What we can say is that the tested sample reveals group-specific strengths and failures that an aggregate score would hide. These differences also motivate including a specialized baseline rather than comparing only general-purpose VLMs.

## 10. Auxiliary analysis: taxonomic specificity

Suggested time: 65s

The rank experiment asks how specific the answer needs to be, while keeping four choices at every rank. All five VLMs obtain higher order than species accuracy on the matched 100-image subset, by 7.0 to 16.0 percentage points. Some intermediate changes are not monotonic. There is also an important boundary on interpreting BioCLIP here. Its row uses direct text queries naming the requested genus, family, or order. The scores of 90, 81, 67, and 76 percent are auxiliary interface results, not our principal hierarchical baseline. They do not establish that the image representation loses coarse biological information. Candidate meanings change with rank, and a species-prediction-to-taxonomy projection would be a different baseline. We list that more controlled comparison as future work.

## 11. A wrong species name and an invalid format are different errors

Suggested time: 60s

Two different failure modes appear in the archived replies. The first is a biological naming disagreement. For example, a reference Viola ocellata receives the prediction Viola tricolor. The genus is the same, but the species criterion is not satisfied. The second is answer-format compliance. GLM produces 115 choice replies that violate the single-letter rule, often by adding a scientific name after the letter. A reply can indicate a candidate preference yet fail the frozen parsing rule. We preserve these strings rather than changing the scoring after observing them. Strict accuracy therefore measures the tested interface, including naming and instruction following. Without an expert image-answerability audit, we also cannot assign every label disagreement to a purely visual recognition failure.

## 12. Discussion and future work

Suggested time: 70s

The discussion leads to four concrete next steps. First, evaluate recent photographs with expert single-image labels to better control pretraining overlap and answerability. Second, add a separately labeled ambiguous-image challenge and test confidence or abstention, rather than forcing every photograph to have an answer. Third, compare output-format protocols and frozen parsing alternatives to quantify how much strict accuracy depends on instruction compliance. Fourth, build a BioCLIP taxonomy-projection baseline: infer a species under a defined candidate pool, then map that prediction to its ancestors. These are proposed experiments, not results already completed. For the current study, the small taxon sample, possible public-photo overlap, and differing preprocessing limit generalization. The main supported finding is the measured comparison of complete interfaces on this fixed dataset.

## 13. BioCLIP anchors the benchmark interpretation

Suggested time: 35s

Our main conclusion returns to the baseline. BioCLIP provides the strongest observed score in the shared four-choice species condition. The highest-scoring VLM is close, but its paired interval does not establish superiority or a reliable separation. Formats, candidate counts, biological groups, and target specificity help explain the scores. Reporting them alongside a specialized baseline gives a clearer assessment than one VLM accuracy. Our contribution is the fixed evaluation protocol and its auditable outcomes, rather than a newly trained recognition model.

## 14. Explore the cases and reproduce the results

Suggested time: 20s

The public release contains the code, frozen questions, source identifiers, raw replies, and scoring rules. The dashboard supports case-level exploration; original photographs use local loading because of source redistribution terms. The QR code opens the results page. Thank you, and we welcome your questions.

## 15. Q&A

Suggested time: 120s — Q&A

We have reserved approximately two minutes for questions. Invite discussion about the BioCLIP comparison, candidate-information effects, public-photo overlap, or the proposed hierarchical baseline. Use the archived evidence and distinguish observed results from planned experiments. Do not read this moderator note aloud.

## 16. Team contribution statement

Suggested time: 0s — grader only, do not present

Grader reference only. Do not present this slide. Siyuan Ma is the first and corresponding author; Yiru Wang and Yaohui Han are coauthors. As confirmed by the team representative, Siyuan Ma led and conducted the experiments. Yiru Wang and Yaohui Han contributed to discussion and presentation preparation. TRAE assisted with data engineering, implementation, API execution, analysis, verification, and drafting. The evaluated model replies were archived independently. Photographic sources and their licences are provided in the accompanying source-credit file and the notes below.

Photographic sources (illustrations, not benchmark inputs):
Zonotrichia capensis — Charles J. Sharp — CC BY-SA 4.0 — https://commons.wikimedia.org/wiki/File:Rufous-collared_sparrow_(Zonotrichia_capensis_costaricensis)_2.jpg
Marmota flaviventris — Original:  Inklein (talk · contribs)
Derivative work:  jjron (talk · contribs) — CC BY-SA 3.0 — https://commons.wikimedia.org/wiki/File:Marmot-edit1.jpg
Coccinella septempunctata — Luc Viatour — CC BY-SA 3.0 — https://commons.wikimedia.org/wiki/File:Coccinella_septempunctata_Luc_Viatour.JPG
Dendrobates auratus — Holger Krisp — CC BY 3.0 — https://commons.wikimedia.org/wiki/File:Dendrobates-auratus-goldbaumsteiger.jpg
Arctium minus — Rudolphous — CC BY-SA 4.0 — https://commons.wikimedia.org/wiki/File:Arctium_minus_(Gewone_klit)_-_Klein_Leeuwenhorst,_Noordwijkerhout,_NL_v2.jpg
Boletus edulis — Holger Krisp — CC BY 3.0 — https://commons.wikimedia.org/wiki/File:Gemeine_Steinpilz_(Boletus_edulis).JPG
