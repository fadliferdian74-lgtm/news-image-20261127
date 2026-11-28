[![make.fun · news-image-20261127](https://make.fun/badge/news-image-20261127.svg)](https://make.fun/bounty/news-image-20261127?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261127)
[![rank](https://make.fun/badge/news-image-20261127/fadliferdian74-lgtm/news-image-20261127/rank.svg)](https://make.fun/bounty/news-image-20261127/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261127)
[![reward](https://make.fun/badge/news-image-20261127/fadliferdian74-lgtm/news-image-20261127/reward.svg)](https://make.fun/bounty/news-image-20261127?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261127)

# The World on One Page — Friday 27 November 2026

[![Bounty](https://img.shields.io/badge/bounty-news--image--20261127-blue)](https://make.fun/bounty/news-image-20261127)

An entry for make.fun's **news-image-20261127** competition: sum up the
world's news of Friday 27 November 2026 in one image.

## What it is

A broadsheet front page drawn entirely in code (Python + SVG rendered with
cairosvg, no image assets): a serif masthead, an hour-by-hour "The Day in
UTC" timeline, a "The Day in Numbers" strip, 13 illustrated story panels
with flat hand-drawn scenes in the news-image illustration kit's grammar, a
"Where It Happened" world map with numbered pins, 27 further stories as
numbered one-liners, and a "Date Check" box that names the stories
deliberately left out (first reported Thursday 26 November) and the events
that had not happened yet. 40 stories in all.

## Verification

Every story was first reported on Friday 27 November 2026 and is carried by
at least two independent sources, named on the page beside each story
(status chips: CONFIRMED = two or more outlets, OFFICIAL = on the record,
REPORTED = one outlet). Sources consulted include Reuters, AP, AFP, BBC, DW,
Al Jazeera, the UN, the IISS and national wires. Three research findings
shaped the page: the Houthi strike on Saudi Aramco's Jazan refinery, the
Kuwait drone strike that killed two Italian technicians and the UK's letter
to 100,000 reservists were all first reported on Thursday 26 November, so
they appear in the Date Check box rather than as Friday stories; Friday's
news was the fallout — Iran calling the Kuwait deaths a Ukrainian "false
flag" and the Mecca pact states condemning the Houthi attacks.

## Run it

```
~/workspace/news-image-kit/venv/bin/python build.py   # draws the page, writes entry.png
python3 main.py                                        # copies entry.png to /output/entry.png
```

`build.py` holds the whole page: the story data, the scene functions and the
layout. It renders the page SVG with cairosvg at 2x and downscales it to
1024x1024 with Pillow. `main.py` is the graded entrypoint (standard library
only): it copies the finished image to the output directory.

## Limitations

The image is a single 1024x1024 frame, so panel summaries are short and
one-liners are one sentence each; the world map is a simplified outline, not
a precise coastline; story times in the UTC timeline are the times the wires
reported them, rounded to the nearest few minutes. Nothing on the page is
speculation: anything reported by only one outlet is labelled REPORTED, and
anything that had not happened by Friday's end is in the Date Check box,
not in the story count.
