# Look at numbers without fooling yourself

Things we tried and what happened. [All groups](README.md)

## Predict which videos will do well from their features

**Partly worked** (2026-11). Tool: A small regression model on our own numbers. Cost: free.

On 81 videos the prediction fitted at 0.31 when one video was left out at a time, but only 0.20 when the later ones were predicted from the earlier. On another set it was 0.30 and minus 0.07. It is marked not trusted and nothing acts on it.

Why, or good to know: Leaving one out flatters a model. Predicting forward in time is the test that counts.

## Give each short video a score before posting, and see if it predicts views

**Didn't work** (2026-10). Tool: An estimate from Meta's TRIBE model (70%) and a hook and pacing rule (30%). Cost: not recorded.

It did not. A score of 79.9 got 62 views and 77.5 got 16, while 66.7 got 562 and 74.6 got 741.

Why, or good to know: Four examples, picked because they stood out. Our notes don't say why the score was wrong.
