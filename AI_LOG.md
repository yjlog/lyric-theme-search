# AI use log

## October 26, 2026 — pre-proposal (Canvas submission date)

I asked Codex to suggest projects related to my background and draft a proposal for lyric theme search. I chose the music retrieval idea because I already had experience with genre labels and access to word counts. I kept the comparison of an inverted index with a full scan and limited the claim to keyword matches because the input discards word order.

## December 8, 2026 — working check-in

I asked Codex to recover the pre-proposal and prepare the check-in. It wrote and ran the first loader. I kept the first 5,000 training tracks as a reproducible check on the join. Only 1,856 had labels, so the final design preserves unlabeled songs.

## December 8, 2026 — repository and revision

I asked Codex to create a private repository, use a conventional LaTeX layout and include a working link. I kept a question about grader access. I initially chose A- and then changed my target to A. Codex updated the PDF and resubmitted it. This raised the target for evaluation and usability.

## December 13, 2026 — implementation and evaluation

I asked Codex to complete the planned system and prepare a concise demonstration. I shared the instructor's optional pipeline suggestion and prioritized the original comparison for this deadline. Codex drafted the modules, tests, documentation, slides and narration, ran the loaders and benchmark, and exercised the app.

The final version keeps the common scoring rule and deterministic tie break. It adds MSD titles and artists so a listener can identify recordings. It stores track positions in compact posting arrays and looks up existing counts instead of duplicating the weights. The genre view uses within-genre rates because the groups differ sharply in size.

A temporary copy replaced accumulation with assignment. The two-term test failed with A, C, B instead of B, A, C. The working version keeps the accumulator and checks both a hand-computed ranking and randomized examples against an independent calculation. The benchmark includes a very common word to show where the advantage narrows.

## December 13, 2026 — recording setup

I asked Codex to put the app and the ranking test in adjacent browser tabs for my recording. I used a local presentation page that reads the falsification line and the test source from this project and runs the same pytest command listed in the README. I kept that page outside the repository because the test runs directly from the command line.

## December 13, 2026 — submission check

I recorded the demonstration and asked Codex to rename the video, make the repository public, verify the deliverables and submit them on Canvas. The README now gives the clone command without the earlier private-access instruction so graders can follow it directly. The search implementation and the recorded ranking test are unchanged.
