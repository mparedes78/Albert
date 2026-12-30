# POC-001-F-R3 — Target result

147/147 target unit tests passed (0.132 s). Native default headset input
(index 1) captured complete seven-second PCM Windows input; a probe
transcribed "Albert Dame la coticatura del dólar". Six consecutive
interactive captures returned 7000 ms audio and no transport failures,
but recognition was inconsistent: "deslobar", "abriu tu", "yo, tuve",
"abri el YouTube", punctuation-only, and an unrelated phrase. Owner
cancelled these requests; no action executed. The explicit open-YouTube
intent was not wired in R3. Native device 17 captured seven seconds with
NO_SPEECH; device 8 twice returned implausibly fast capture and was
rejected. Integrated microphone index 18 captured seven seconds,
rms 1721, peak 32551, transcribed "How do you do?" while the owner said
"Albert abrí YouTube". High peak is near full scale; clipping was not
measured. This evidence supports testing STT quality independently of
capture duration, not a conclusion of defective hardware or driver.
