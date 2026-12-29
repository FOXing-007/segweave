# Last-frame continuation workflow

This is the workflow Segweave was built for: turning several short generated
segments into one continuous piece without losing track of hand-off frames or
seams.

## 1. Plan the beats

Split the idea into segment-sized beats (for example 4 × 8 seconds). Write one
prompt per beat. Prompts after the first should describe *continuation* — what
keeps moving, what changes, and where the camera goes — rather than restarting
the scene description from zero.

## 2. Generate and hand off

```bash
segweave probe seg1.mp4
segweave last-frame seg1.mp4 seg1-last.png
```

Use `seg1-last.png` as the start image for segment 2, then repeat:

```bash
segweave last-frame seg2.mp4 seg2-last.png
# generate seg3.mp4 from seg2-last.png
```

Keep the same aspect ratio across segments when your generator allows it.
Segweave can normalize mismatches, but matching inputs preserve the most detail.

## 3. Join

For last-frame chains, hard-cut:

```bash
segweave concat joined.mp4 seg1.mp4 seg2.mp4 seg3.mp4
```

For independently generated shots that almost match, use a short crossfade:

```bash
segweave stitch joined.mp4 shot1.mp4 shot2.mp4 --fade 0.3
```

## 4. Inspect seams before you publish

If each segment is about 8 seconds, the seams are near 8s and 16s:

```bash
segweave seams joined.mp4 seam-sheet.png --at 8,16
segweave scenes joined.mp4
```

Look for duplicated hand-off frames, sudden jumps, ghosting, or a freeze at the
start of a segment. If one segment is bad, regenerate only that segment from
the previous hand-off frame instead of redoing the whole chain.

## 5. Deliver without making it blurry

```bash
segweave deliver joined.mp4 final.mp4 --crf 20
```

Delivery encoding keeps the source resolution by default. Lower CRF means
higher quality and a larger file; CRF 18–20 is a good range for creator work.
Avoid re-encoding the same file repeatedly — keep `joined.mp4` as your master
and encode delivery copies from it.
