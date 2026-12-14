# Demo video script (85 seconds)

Record at 1440 x 900 with the browser zoomed to 110%. Use **Recorded runs** for anything that has to appear on cue: a
live whole-corpus call takes between one and eight minutes, plus any queue. The page labels a recorded run with its date, so leave that visible.

Setup: `HIC_PUBLIC=1 uv run hic serve`, then open http://127.0.0.1:8787. Recorded runs need no key, and `HIC_PUBLIC=1` hides the text of the copyrighted books. Wait for the
corpus table to fill in.

| Time | On screen | Say |
| --- | --- | --- |
| 0:00-0:12 | Title and empty form | "This is Hawrami, an endangered language from the mountains between Iran and Iraq. I understand it when I hear it, but I can't read it." |
| 0:12-0:26 | Scroll the corpus table slowly | "So I gave Savant a grammar, glossaries, folk tales, the New Testament and thousands of translated sentences. That's 3.6 million tokens in one prompt. Nothing was trained, and there's no search index." |
| 0:26-0:38 | Recorded runs: "I did not see your brother, but my sister saw him yesterday." In the **Whole corpus** column click the second word, براکەیتم ("your brother"), so that entry NEW 43 opens | "Now it translates both ways, and every answer cites entries I can open. Here's the one for 'your brother': I saw your brother in the city." |
| 0:38-0:54 | Recorded runs: "Question: stories that mention money" | "I can also ask about all of it at once. Which stories mention money? Reading everything, Savant found 11 of the 14. The best search setup, told to look only in the stories, found all 14." |
| 0:54-1:02 | Recorded runs: "Question: verbs that never occur in the stories" | "Which verbs never appear in the stories? That went the other way: 18 of 20, against 12." |
| 1:02-1:17 | README, the table under "What we found", full screen | "The corpus adds eight points over the model alone. Good search does slightly better on translation, and beats it on these questions if somebody builds the right filter. Here it's one prompt for both." |
| 1:17-1:25 | The repo page | "The code, the tests and the loader that rebuilds the prompt are in the repo." |

Times assume a calm 150 words a minute (184 words). You can also say the sentence in the third row aloud in Hawrami, if you have practised it by ear.

The money question was picked because its gap (15 points of F1 in favour of filtered search) is easy to follow and close to the average of 19. The second one, verbs that
never occur in the stories, is one of only two where full context did better, so keep the words "that went the other way".

Check before recording:
- Under each translation the page shows a **Reading** line: the Hawrami in Latin letters, written by Savant. It is there so that you can say the sentence
  aloud. Nobody has checked it, so use it only if it sounds right to you.
- Don't use the synthetic review voice in the video.
- If you finish the optional listening review, you can add a line about it, quoting `results/listening.json`.
- Don't show BIT or CKB entries on camera. They come from books in copyright and are not in the repo. The setup command
  above hides their text.
- No terminal window that shows environment variables.
