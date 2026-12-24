Delving into LLM-assisted writing in biomedical
publications through excess vocabulary
Dmitry Kobak

1

, Rita González-Márquez
1

, Emőke-Ágnes Horvát

2,†

, and Jan Lause

1,†

Hertie Institute for AI in Brain Health, University of Tübingen, Germany
2

arXiv:2406.07016v5 [cs.CL] 3 Jul 2025

1,†

Northwestern University, Evanston, Illinois, USA
†

Alphabetic order

dmitry.kobak@uni-tuebingen.de

September 15, 2025
Abstract
Large language models (LLMs) like ChatGPT can generate and revise text with human-level performance. These
models come with clear limitations: they can produce inaccurate information, reinforce existing biases, and be easily
misused. Yet, many scientists use them for their scholarly writing. But how wide-spread is such LLM usage in the
academic literature? To answer this question for the field of biomedical research, we present an unbiased, large-scale
approach: we study vocabulary changes in over 15 million biomedical abstracts from 2010–2024 indexed by PubMed,
and show how the appearance of LLMs led to an abrupt increase in the frequency of certain style words. This excess
word analysis suggests that at least 13.5% of 2024 abstracts were processed with LLMs. This lower bound differed across
disciplines, countries, and journals, reaching 40% for some subcorpora. We show that LLMs have had an unprecedented
impact on scientific writing in biomedical research, surpassing the effect of major world events such as the Covid
pandemic.

1

Introduction

Silva, 2024). These worries sparked attempts to track the
footprint of LLM-assisted writing in scientific texts.

When the world changes, human-written text changes. Major events like wars and revolutions affect word frequency
distributions in text corpora (Bochkarev et al., 2014). The
rise and fall of scientific disciplines is traceable in scholarly writing (Hall et al., 2008; Bizzoni et al., 2020). Do
technological advances leave a similar footprint on our
writing?
With the release of ChatGPT in November 2022, human
writing underwent an unprecedented change: For the first
time, a large language model (LLM) was widely available
that could generate and revise texts with human-like performance in several domains — including academia (Ahmed
et al., 2023), where many have hoped that LLMs might
lead to more equity (Berdejo-Espinola and Amano, 2023).
Many researchers have since integrated LLMs in their daily
writing tasks (Van Noorden and Perkel, 2023) and even
co-authored papers with LLMs (Stokel-Walker, 2023). This
has led to worries about research integrity, factual mistakes
in LLM-generated content (Mittelstadt et al., 2023; Lindsay, 2023; Walters and Wilder, 2023; Ji et al., 2023; Zhang
et al., 2023), and misuse of LLMs by so-called paper mills
that produce fake publications (Kendall and Teixeira da

Recent approaches attempting to quantify the increasing
use of LLMs in scientific papers all build on the idea that
LLM-written text differs from human-written text (Lazebnik and Rosenfeld, 2024; Desaire et al., 2023) and fall in
three groups. One group of studies employed LLM detectors (Tang et al., 2024b), which are blackbox models
trained to detect LLM writing based on ground-truth human and LLM texts (Akram, 2024; Cheng et al., 2024; Liu
and Bu, 2024; Picazo-Sanchez and Ortiz-Martin, 2024).
Another group of works explicitly modeled word frequency
distribution in scientific corpora as a mixture distribution
of texts produced by humans and by LLMs, again estimated using ground-truth human and LLM texts (Liang
et al., 2024b,a; Geng and Trotta, 2024; Astarita et al.,
2024). The third group of studies relied on lists of marker
words, known to be over-used by LLMs, which are typically
stylistic words unrelated to the text content (Gray, 2024;
Liu and Bu, 2024; Matsui, 2024).
All of these approaches share one common limitation:
they require a ground-truth training set of LLM- and
human-written texts. Usually, human-written texts are
1

Kobak et al.

delves

0.003

0.04

0.20

0.001

0.02

0.15

0.00

these

0.250
0.225
0.200
0.175
0.150

0.34
0.32
0.30

pandemic

0.13
0.12
0.11
0.10
0.09

ebola

0.001

0.006

convolutional

0.004

0.02

0.002

4

0

202

6

202

2

4

0

202

202

6

0.000

2

4

0

202

6

202

201

201

2

0.000

201

0.00

2

Results

2.1

Excess words indicate widespread
LLM usage

We downloaded all PubMed abstracts until the end of
2024 and used all 15.1 M English-language abstracts from
2010 onwards (after cleaning them from contaminating
strings, see Methods). We then computed the matrix of
word occurrences that shows which abstracts contain which
words, resulting in a 15.1 M × 273 K sparse binary matrix.
For each word and each year, we found the number of
abstracts in that year that the word appeared in, and
obtained its occurrence frequency p by normalizing with
the total number of papers published in that year. Our
main analysis focused on 26.7 K words with p > 10−4 in
both 2023 and 2024. With over 1 million abstracts per
year, this corresponds to >100 usages per year.
Some words strongly increased their occurrence frequency in 2023–2024 (Figure 1). To quantify this increase,
we calculated counterfactual expected frequency in 2024
based on the linear extrapolation of word frequencies in
2021 and 2022 (see Methods). Note that we did not use
2023 frequencies for calculating the expected frequency, because they could already have been affected by LLM usage.
Comparing the empirical 2024 frequency p with the expected 2024 frequency q, we obtained the excess frequency
gap δ = p − q and the excess frequency ratio r = p/q as
two measures of excess usage. These two measures are
complementary. The frequency gap is well-suited to highlight excess usage of frequent words, while the frequency
ratio points to the excess usage of infrequent words. For
example, frequency increases from 0.001 to 0.01 and from
0.5 to 0.6 are both noteworthy. Yet, the former frequency
increase is captured by a high r value whereas the latter
has a high δ value.
Across all 26.7 K words, we found many with strong
excess usage in 2024 (Figure 2). Less common words with
strong excess usage included delves (r = 28.0), underscores
(r = 13.8), and showcasing (r = 10.7), together with their
grammatical inflections (Figure 2a). More common words
with strong excess usage included potential (δ = 0.052),
findings (δ = 0.041), and crucial (δ = 0.037) (Figure 2b).
Is this unusual, or do similar frequency changes happen
every year? For comparison, we did the same analysis for
all years from 2013 to 2023 (Figures S1–S4). We found
words like ebola with r = 9.9 in 2015 and zika with r = 40.4
in 2017, but from 2013 until 2019, no single word has ever
shown excess frequency gap δ > 0.01. This changed during
the Covid pandemic: in 2020–2022 words like coronavirus,
covid, lockdown, and pandemic showed very large excess
usages (up to r > 1000 and δ = 0.06), in agreement
with the observation that the Covid pandemic had an
unprecedented effect on biomedical publishing (GonzálezMárquez et al., 2024).
To compare the size of excess vocabulary between years,
we defined as excess words all words with δ > 0.01 or
log10 r > log410 2 log10 p where p is frequency in 2024 (see

important

201

0.04

0.10

significant

201

Frequency

0.36

potential

0.25

0.002

0.000

Frequency

crucial

0.06

201

Frequency

Delving into LLM-assisted writing in biomedical publications

Figure 1: Frequencies of PubMed abstracts containing several
example words. Black lines show counterfactual extrapolations
from 2021–2022 to 2023–2024. We manually selected words to
illustrate the diversity of frequency time courses. The first six
words are affected by LLMs; the last three relate to major events
that influenced scientific writing and are shown for comparison.

obtained from pre-LLM years, while LLM-written texts are
generated by a set of prompts. This setup can introduce
biases (Tang et al., 2024b), as it requires assumptions on
which models scientists use for their LLM-assisted writing,
and how exactly they prompt them. Furthermore, work
based on LLM detector models suffers from their blackbox nature, as it does not allow further interrogation of
the results on the word level, which can make their interpretation difficult. Most importantly, all existing work
focuses on detecting LLM texts, and none has attempted
to systematically compare or relate LLM-induced changes
in scientific writing to previous shifts in scholarly texts.
This begs the question if the nature and magnitude of the
observed changes are comparable to changes that regularly
occur due to changing fashions, rising research topics, and
global events such as the Covid-19 pandemic — or if LLMs
impact scientific writing in an unprecedented way.
Here, we suggest a novel, data-driven approach to track
LLM usage without requiring a labeled corpus of humanwritten versus model-generated texts. We were inspired by
studies of excess mortality (Islam et al., 2021; Karlinsky
and Kobak, 2021; Msemburi et al., 2023) that looked at the
excess of fatalities during the Covid pandemic compared to
pre-Covid mortality. We adapt this idea to LLM-induced
changes in word usage and track the excess use of words
after the release of ChatGPT-like LLMs compared to preLLM years. Applying this analysis to the corpus of over 15
million 2010–2024 biomedical abstracts from the PubMed
library allowed us to track changes in scientific writing over
the last decade in the large field of biomedical research. We
found that the LLM-induced changes were unprecedented
in both quality and quantity.
2

Kobak et al.

Delving into LLM-assisted writing in biomedical publications

b 0.05

chatgpt

Frequency gap between 2024 and 2022

Frequency ratio between 2024 and 2022

a 102

delves
steatotic
10

delved

1

showcasing

excels
grappling

10

underscores
underscore

garnered
aligning

offering
pivotal
notably
additionally
significant

0

10

4

10

3

2

10
Frequency in 2024

10

1

10

potential
significant
findings these

0.04

crucial
exhibited
insights
comprehensive

0.03

notably
enhancing
valuable
highlights
underscores
pivotal

0.02
0.01
0.00
4
10

0

10

3

while
this

through
their

2

10
Frequency in 2024

10

1

10

0

Figure 2: Words showing increased frequency in 2024. (a) Frequencies in 2024 and frequency ratios (r). Both axes are on
log-scale. Only a subset of points are labeled for visual clarity. The dashed line shows the threshold defining excess words (see
text). Words with r > 90 are shown at r = 90. Excess words were manually annotated into content words (blue) and style words
(orange). (b) The same but with frequency gap (δ) as the vertical axis. Words with δ > 0.05 are shown at δ = 0.05.

a 1.0

nouns
verbs
adjectives
other

de
lve
s

400

0.8

0.4

4

2

202

0

202

8

202

6

201

4

201

201

4
202

2

0

202

8

202

6

201

4

201

Figure 3: (a) Number of excess words per year, decomposed
into the excess content words and excess style words. In each
year, we show, as an example, the word with the highest frequency ratio r among excess words with p > 0.0015 and r > 3
(in blue). (b) Number of excess words per year, decomposed
into nouns, verbs, and adjectives.

0.136

0.12

0.6

0.0
4
10

0

201

b 0.14

Observed
frequency
Expected
frequency

0.2

ch

100

atg
pt

200

booster
omicron

covid

Frequency

300

sars

Excess words

b

content words
style words
other

Frequency gap ( )

a 500

0.10
0.08
0.06
0.04
0.02

10

3

2

10
10
Threshold

1

10

0

0.00
4
10

10

3

2

10
10
Threshold

1

10

0

Figure 4: (a) Observed frequency (P ) and counterfactual
expected frequency (Q) in 2024 of abstracts containing at least
one of the excess style words from 2024 with frequency p below
a given threshold. (b) The frequency gap ∆ = P − Q as a
function of the threshold.

remdesivir, etc.), whereas the excess vocabulary in 2024
consisted almost entirely of style words (Figure 3a). We
also manually assigned part of speech to each excess word.
Content words were predominantly nouns (79.2%), and
hence most excess words prior to 2024 were nouns. In
contrast, out of all 379 excess style words in 2024, 66%
were verbs and 14% were adjectives (Figure 3b).

dashed lines in Figure 2); these thresholds were chosen
such that most words in pre-Covid years were well below
(Figures S1–S4). The number of excess words showed a
marked rise during the Covid pandemic (up to 190 words
in 2021) followed by an even larger rise (to 454) in 2024
(Figure 3), roughly one year after ChatGPT was released.
Note that this counts grammatical inflections (such as delve,
delves, delving, and delved ; or mask and masks) multiple
times. Counting only unique word lemmas still put 2024
on a clear first place: 343 unique lemmas in 2024 vs. 180
in 2021 (Figure S5).
We manually annotated all 900 unique excess words from
2013–2024 into content words (51.3%), like masks or convolutional, and style words (45.2%), like intricate or notably
(and a small number of ambiguous words, see Methods).
The excess vocabulary during the Covid pandemic consisted almost entirely of content words (such as respiratory,

2.2

Combining excess words puts a lower
bound on LLM usage

The unprecedented increase in excess style words in 2024 allows to use them as markers of LLM usage. Each frequency
gap δ for a single marker word gives a lower bound on the
fraction of abstracts that went through LLMs in 2024. For
example, δ = 0.052 for the LLM style marker word potential means that in 2024 there were 5.2 percentage points
more abstracts containing that word than expected based
3

Kobak et al.

b

0.60
0.55

Frequency

0.50

0.136

0.45
0.40
0.35
0.30
0.25

re 1)
Ra s (29
d
r
wo
on )
mm 10
Coords (
w

c

Fields

0.30

English-speaking
Other

computation
environmenthealthcare

0.25

d

Countries

0.20

Frequency

e

0.8
0.6
0.4
0.2
0.0

computation

0.24

Taiwan
Iran
Thailand

MDPI
Frontiers

0.15
Nature family

0.10
0.05
0.00

Nature+Science+Cell

ethics rehabilitation
United Kingdom

ecology

0.0
0.1
0.2
0.3
0.0
0.1
0.2
0.3
Frequency gap based on rare words
Frequency gap based on rare words
environment bioinformatics
UK
China
Cureus
Sensors
Frontiers
MDPI

0.20

Journals
Sensors

20
12
20
16
20
20
20
24

0.20

0.134

Frequency gap based on common words

a

Delving into LLM-assisted writing in biomedical publications

0.21

0.04

0.20

0.20

0.25

0.20

0.21

0.0
0.1
0.2
0.3
Frequency gap based on rare words
Nature family China comp. Korea Sensors

0.10

0.41

0.34

Figure 5: (a) Frequency of abstracts containing at least one word from a given word group. (b) Frequency gap estimates for
various fields identified based on journal names (González-Márquez et al., 2024). (c) Frequency gap estimates for various countries.
(d) Frequency gap estimates for various journals. Gray circles show multiple journals grouped together. (e) Frequencies as in (a)
for various PubMed subsets; ∆ = (∆common + ∆rare )/2 values are shown.

on the 2021–2022 data, suggesting that at least 5.2% of all
abstracts in 2024 went through an LLM. We reasoned that
combining multiple marker words together can increase the
lower bound.
For a given set of marker words G, we computed its
frequency gap ∆G = PG − QG where PG and QG are the
observed and the expected fraction of abstracts containing
at least one of the words from G. As above, we interpret
∆G as a lower bound on the LLM usage. Note that this does
not assume independence between words in G. To avoid a
computationally expensive combinatorial search for a set
of words with the highest ∆G , we used two independent
heuristics to form two separate sets, focusing on either rare
or common style excess words.
To create the rare set, we grouped all 2024 excess style
words with frequency p < T and computed the frequency
gap ∆rare as a function of threshold T (Figure 4). We
obtained the highest ∆rare value with T = 0.02, resulting
in a set of 291 words (Figure S6). The frequency gap was
∆rare = 0.136, putting the lower bound on the LLM usage
in 2024 at 13.6% (Figure 5a). Importantly, this is only
a lower bound because some of the abstracts that did go
through an LLM may fail to contain any of the style words
we selected here (see Discussion).
To create the common set, we grouped together excess
style words with high individual δ values, manually adjusting the selection to maximize the frequency gap ∆common .
This led to the following set of 10 words: across, additionally, comprehensive, crucial, enhancing, exhibited, insights,
notably, particularly, within. This set yielded a very similar frequency gap as the rare words: ∆common = 0.134
(Figure 5a).
As the rare and the common sets were non-overlapping,
both serve as an independent estimate of the lower bound.

Averaging the two estimates, we obtained ∆ = (∆common +
∆rare )/2 = 0.135 as our final estimate of the lower bound
of LLM usage (13.5%).
For comparison, using the set of four excess content
words from 2021, covid, pandemic, coronavirus, and sars,
yielded frequency gap ∆ = 0.069. This shows that the
LLM usage in 2024 was at least two times higher than the
size of Covid-related literature in 2021.

2.3

Lower bounds differed between subcorpora

We performed the same analysis as above by various subgroups of PubMed papers. We computed frequency gaps
∆common and ∆rare for different biomedical fields, affiliation
countries, journals, and men and women among the first
and the last authors, inferred from their first names (see
Methods). Note that we based all our ∆ estimates on the
same two sets of excess style words as before. While there
may be additional subcorpus-specific excess words, using
the same sets of marker words ensures a fair and consistent
comparison between the subcorpora.
We found pronounced heterogeneity among most of these
categories. Computational fields like computation and
bioinformatics showed ∆ ≈ 0.20 (Figure 5b). Among
countries, some English-speaking countries like United
Kingdom and Australia showed ∆ ≈ 0.05, while countries
like China, South Korea, and Taiwan showed ∆ ≈ 0.20
(Figure 5b). The difference between inferred genders was
minor (0.09 for male and 0.07–0.08 for female, both for the
first and the last authors).
Among individual journals, we found very high ∆ values,
e.g. 0.25 for Sensors (an open access journal published by
MDPI) and 0.20 for Cureus (an open access journal with
4

Kobak et al.

Delving into LLM-assisted writing in biomedical publications

simplified review process, published by Springer Nature).
We analyzed several groups of journals pooled together
and found high ∆ for MDPI (0.21) and Frontiers (0.20)
journals. For very selective high-prestige journals like
Nature, Science, and Cell, and for Nature family journals,
∆ was much lower (0.07 and 0.10 respectively), suggesting
that easily-detectable LLM usage was negatively correlated
with perceived prestige.
To find subgroups with the strongest effect, we looked
at intersections of different groups and found ∆ = 0.34
for papers from South Korea published in Sensors and
∆ = 0.41 for computation papers from China. An even
more fine-grained analysis based on the t-SNE embedding
(Van der Maaten and Hinton, 2008) of 2022–2024 papers
showed some areas with local ∆ ≈ 0.50 (Figure S7), such
as, for example, a cluster of papers on deep-learning-based
object detection, with predominantly Chinese affiliations
and with the majority published in MDPI’s Sensors.

3

marker words are not contributing to our estimates, so the
true fraction of LLM-processed abstracts is likely higher.
Interpretation and limitations Our estimated lower
bound on LLM usage ranged from below 5% to over 40%
across different PubMed-indexed research fields, affiliation
countries, and journals. This heterogeneity could correspond to actual differences in LLM adoption. For example,
the high lower bound on LLM usage in computational
fields (20%) could be due to computer science researchers
being more familiar with and willing to adopt LLM technology. In non-English speaking countries, LLMs can help
authors with editing English texts, which could justify
their extensive use. Finally, authors publishing in journals
with expedited and/or simplified review processes might
be grabbing for LLMs to write low-effort articles.
However, the heterogeneity in lower bounds could also
point to other factors beyond actual differences in LLM
adoption. First, it could highlight non-trivial discrepancies
in how authors of different linguistic backgrounds censor
suggestions from writing assistants, thereby making the
use of LLMs non-detectable for word-based approaches
like the one we developed here. It is possible that native
and non-native English speakers actually use LLMs equally
often, but native speakers may be better at noticing and
actively removing unnatural style words from LLM outputs.
Our method would not be able to pick up the increased
frequency of such more advanced LLM usage. Second, publication timelines in computational fields are often shorter
than in many biomedical or clinical areas, meaning that
any potential increase in LLM usage can be detected earlier in computational journals. Third, the same is true for
journals and publishers with faster turnaround times than
thoroughly reviewed, high-prestige journals. Our method
can easily be used to reevaluate these results after a couple
of publication cycles in all fields and journals. We expect
the lower bounds documented here to increase with these
longer observation windows.
Given these potential explanations for the heterogeneity
in the lower bound of LLM use for scientific editing, our
results indicate widespread usage in most PubMed-indexed
fields, countries, and journals, including the most prestigious ones. We argue that the true LLM usage in biomedical publishing may be closer to the highest lower bounds
we observed, as those may be corpora where LLM usage is
the most naı̈ve and the easiest to detect. These estimates
are above 30%, which is in line with recent surveys on
researchers’ use of LLMs for manuscript writing (Van Noorden and Perkel, 2023). Our results show how those selfreported behaviors translate into real-world LLM usage in
final publications.
Finally, while our approach can detect unexpected lexical changes, it cannot separate different causes behind
those changes, like multiple emerging topics or multiple
emerging writing style changes. For example, our approach
cannot distinguish word frequency increase due to direct
LLM usage from word frequency increase due to people
adopting LLM-preferred words and borrowing them for

Discussion

Summary In this paper, we leveraged excess word usage to show how LLMs have affected scientific writing in
biomedical research. We found that the effect was unprecedented in quality and quantity: hundreds of words
have abruptly increased their frequency after ChatGPTlike LLMs became available. In contrast to previous shifts
in word popularity, the 2023–2024 excess words were not
content-related nouns, but rather style-affecting verbs and
adjectives that LLMs prefer.
Our analysis is performed on the corpus level and cannot
identify individual abstracts that may have been processed
by an LLM. Still, the following examples from three real
2023 abstracts illustrate the LLM-style flowery language:
• By meticulously delving into the intricate web
connecting [...] and [...], this comprehensive chapter
takes a deep dive into their involvement as significant
risk factors for [...].
• A comprehensive grasp of the intricate interplay
between [...] and [...] is pivotal for effective therapeutic strategies.
• Initially, we delve into the intricacies of [...], accentuating its indispensability in cellular physiology,
the enzymatic labyrinth governing its flux, and the
pivotal [...] mechanisms.
Our analysis of the excess frequency of such LLM-preferred
style words suggests that at least 13.5% of 2024 PubMed
abstracts were processed with LLMs. With ∼1.5 million
papers being currently indexed in PubMed per year, this
means that LLMs assist in writing at least 200 000 papers
per year. This estimate is based on LLM marker words
that showed large excess usage in 2024, which strongly
suggests these words are preferred by LLMs like ChatGPT
that became popular by that time. Importantly, this is
only a lower bound: abstracts not using any of the LLM
5

Kobak et al.

Delving into LLM-assisted writing in biomedical publications

their own writing. For spoken language, there is emerging
evidence for such influence of LLMs on human language
usage (Yakura et al., 2024). However, we hypothesize that
this effect is much smaller and much slower. Similarly, we
cannot distinguish the influence of different LLMs.

harder to spot errors in LLM-generated literature reviews
or discussion sections.
Furthermore, LLMs can mimic biases and other deficiencies from their training data (Bender et al., 2021; Navigli et al., 2023; Bai et al., 2024; Choudhury, 2023), or
even outright plagiarise (McCoy et al., 2023). This makes
LLM outputs less diverse and novel than human-written
text (Padmakumar and He, 2023; Alvero et al., 2024). Such
homogenisation can degrade the quality of scientific writing. For instance, all LLM-generated introductions on a
certain topic might sound the same and would contain the
same set of ideas and references, thereby missing out on innovations (Nakadai et al., 2023) and exacerbating citation
injustice (Dworkin et al., 2020). Even worse, it is likely
that malign actors such as paper mills will employ LLMs to
produce fake publications (Kendall and Teixeira da Silva,
2024).

Related work Our results go beyond other studies on
detecting LLM fingerprints in academic writing. Gray
(2024) described a 2-fold increase in frequency for the
words intricate and meticulously in 2023, while Liang et al.
(2024b) identified pivotal, intricate, showcasing, and realm
as the top LLM-preferred words based on a corpus of
LLM-generated text. Our study is the first to perform a
systematic search for LLM marker words based on excess
usage in published scientific texts. We found 379 style
words with highly elevated frequencies in 2024, and indeed
all the above examples appear in our list.
Some studies have reported differences in estimated LLM
usage between English- and non-English-speaking countries (Cheng et al., 2024; Liu and Bu, 2024; Picazo-Sanchez
and Ortiz-Martin, 2024), academic fields (Akram, 2024),
and publishing venues. For example, Liang et al. (2024b)
estimated the fraction of LLM-assisted papers in early 2024
to vary between 7% for Nature Portfolio papers and 17%
for computer science preprints. Importantly, our analysis
is based on 5–200 times more papers per year than these
prior works, which allowed us to study LLM adoption with
greater statistical power and across a much larger diversity
of countries, fields, and journals.
Importantly, our approach has two conceptual advantages over previous work: First, all prior studies relied
on ground-truth LLM-generated and human-written scientific texts. Such datasets can easily be biased (Tang
et al., 2024b), with no guarantee that the corpus of LLMgenerated texts is representative of all LLM use cases
occurring in actual scholarly practice. In contrast, our
analysis avoids this limitation by detecting emerging LLM
fingerprints directly from published abstracts. Second, our
approach is not restricted to LLM usage and can be applied to abstracts from previous years. This allowed us to
put the LLM-induced changes in scientific writing into a
historic context (e.g., comparing the influence of LLMs to
the influence of the Covid-19 pandemic), and to conclude
that these changes are without precedent.

Our work shows that LLM usage for scientific writing is on the rise despite these substantial limitations.
How should the academic community deal with this
development? Some have suggested to use retrievalaugmented LLMs that provide verifiable facts from trusted
sources (Lewis et al., 2020; Borgeaud et al., 2022; Ahmed
et al., 2023) or let the user provide all relevant facts to the
LLM in order to protect scientific literature from accumulating subtle inaccuracies (Mittelstadt et al., 2023). Others
think that for certain tasks like peer reviewing, LLMs are
ill-suited and should not be used at all (Lindsay, 2023). As
a result, publishers and funding agencies have put out various policies, banning LLMs in peer review (Kaiser, 2023;
Brainard, 2023), as co-authors (Thorp, 2023), or undisclosed resource of any kind (Brainard, 2023). Data-driven
and unbiased analyses like ours can be helpful to monitor
whether such policies are ignored or adhered to in practice.
In conclusion, our work showed that the effect of LLM
usage on scientific writing is truly unprecedented and outshines even the drastic changes in vocabulary induced by
the Covid-19 pandemic. This effect will likely become
even more pronounced in the future, as one can analyze
more publication cycles and LLMs are likely to increase
in adoption. At the same time, LLM usage can be welldisguised and hard to detect, so the true extent of their
adoption is likely already higher than what we measured.
This trend calls for a reassessment of current policies and
regulations around the use of LLMs for science. Our analysis can inform the necessary debate around LLM policies
by providing a measurement method for LLM usage that is
urgently needed (Brinkmann et al., 2023; Heersmink, 2024).
Our excess word approach could help to track future LLM
usage, including scientific (grant applications and peer review) and non-scientific (news articles, social media, prose)
use cases. We hope that future work will meticulously delve
into tracking LLM usage more accurately and assess which
policy changes are crucial to tackle the intricate challenges
posed by the rise of LLMs in scientific publishing.

Implications and policies What are the implications of
this ongoing revolution in scientific writing? Scientists use
LLM-assisted writing because LLMs can improve grammar,
rhetoric, and overall readability of their texts, help translate to English, and quickly generate summaries (Van Veen
et al., 2024; Zhang et al., 2024). However, LLMs are
infamous for making up references (Walters and Wilder,
2023), providing inaccurate summaries (Tang et al., 2024a;
Kim et al., 2024), and making false claims that sound
authoritative and convincing (Mittelstadt et al., 2023; Ji
et al., 2023; Zhang et al., 2023; Zheng and Zhan, 2023).
While researchers may notice and correct factual mistakes
in LLM-assisted summaries of their own work, it may be
6

Kobak et al.

Delving into LLM-assisted writing in biomedical publications

4

Materials and Methods

4.3

4.1

Dataset

To avoid possible divisions by zero, all frequencies were
always computed as p = (a + 1)/(b + 1), where a is the
number of abstracts in a given year containing a given
word, and b is the total number of abstracts in that year.
When computing excess words in year Y , we only
looked at words with frequencies above 10−4 both in
year Y and Y − 1. To do the linear extrapolation,
we took the frequencies p−3 in year Y − 3 and p−2 in
year Y − 2 and computed the counterfactual projection
q = p−2 + 2 · max{p−2 − p−3 , 0}. This way, q was always at
least as large as p−2 (see Figure 1), resulting in conservative
estimates of r = p/q and δ = p − q.

We used the annual PubMed snapshot released in the beginning of 2025 (https://ftp.ncbi.nlm.nih.gov/pubmed/
baseline/), containing files from pubmed25n0001.xml.gz
to pubmed25n1274.xml.gz. We parsed the XML files as
described in our prior work (González-Márquez et al., 2024),
applying the same filtering criteria, to extract the abstract
texts and some metadata, keeping only complete Englishlanguage abstracts with length 250–4000 characters. This
resulted in 24 814 136 abstracts. We then only analyzed
papers with publication years from 2010 to 2024, giving us
15 103 888 abstracts for analysis.
For each paper, we defined the affiliation country as the
country of the first affiliation of the first author. We assigned papers to the 39 fields taken from González-Márquez
et al. (2024) based on the journal names: for example, all
papers from all journals containing the word neuroscience
(such as The Journal of Neuroscience or Nature Neuroscience) were assigned to the ‘neuroscience’ field. We used
the first names of the first and the last authors to infer
their genders via the gender package (Blevins and Mullen,
2015). Our gender inference aims to capture perceived
gender based on first name and is only approximate. The
inference model has clear shortcomings, including limited
US-based training data. Moreover, some first names are
inherently gender-ambiguous. We were able to infer genders only for 55% of the authors. See González-Márquez
et al. (2024) for further details.

4.2

4.4

Statistical analysis

Word annotations and lemmatisation

We identified 900 unique excess words (surpassing our
thresholds on r or δ) from 2013 to 2024. Some of these
words showed excess usage in multiple years. We sorted
the list alphabetically and annotated them as content and
style words while being blinded to the year in which they
were selected as excess words. We assigned parts of speech
(nouns, adjectives, verbs, etc.) in the same way. In case
of doubt, the words were discussed between the authors.
When we were not certain whether a word was content or
style because of ambiguous usage, we did not label this
word as either content or style.
To lemmatise the words for Figure S5, we used
WordNetLemmatizer() from the Python NLTK library (Bird et al., 2009), and manually added several
lemmas such as chatbots→chatbot and circrnas→circrna.
We also converted British spelling to the US spelling using
a dictionary from https://github.com/hyperreality/
American-British-English-Translator.

Pre-processing

Many abstracts in PubMed data contain strings, usually
either in the beginning or in the end, that are not technically part of the abstract text. This can be, for example,
“Communicated by:” followed by the name of the editor; or
“Copyright ©” followed by the name of the publisher; or
“How to cite this article:” followed by the citation string.
Such strings often appear in abstracts from a particular
journal starting from a particular year, and in this case
are picked up by our analysis of excess words.
We spent substantial effort to clean the abstracts from
all such contaminating strings, using over 100 regular expressions to find and eliminate them. Overall, 286 744
abstracts were affected by our cleaning procedure. We
have also entirely erased 3 514 abstracts of errata, corrigenda, correction, or retraction notices (identified based
on titles).
We then computed a binary word occurrence matrix
using
CountVectorizer(binary=True, min df=1e-6)
from Scikit-learn (Pedregosa et al., 2011), obtaining
a 15 103 888 × 362 441 sparse matrix. We focused the
subsequent analysis on 273 112 words consisting of at least
four letters and composed only out of the 26 letters of
English alphabet. Note that different strings (e.g. mask
and masks) were treated as two distinct words.

4.5

Subgroup analysis

For the analysis presented in Figure 5 we separately analysed the following subgroups: 50 affiliation countries with
the most papers in our dataset; 100 journals with the most
papers in our dataset in 2024; all 39 fields taken from
González-Márquez et al. (2024); male and female inferred
genders of the first and of the last authors.
We also analyzed several groups of journals pooled together: (1) Nature, Science, and Cell ; (2) 31 specialized
Nature family journals established in 2018 or earlier (from
Nature Aging to Nature Sustainability); (3) all Frontiers
journals called Frontiers *; (4) all journals published by
MDPI, selected based on their PubMed names * (Basel,
Switzerland).
Subgroups were assigned ∆ values only if they contained
at least 300 papers in each year from 2018 to 2023.

4.6

LLM usage

We did not use any LLMs for writing or editing the
manuscript.
7

Kobak et al.

4.7

Delving into LLM-assisted writing in biomedical publications

Data and code availability

scientific publications in astronomy.
arXiv:2406.17324, 2024.

Our analysis code in Python is available at https:
//github.com/berenslab/llm-excess-vocab.
The
362 442 × 15 matrix of yearly word occurrences (for each
word and year, the number of abstracts in that year containing that word; the additional last row contains the
total number of abstracts in that year) is available in our
Github repository as a csv.gz file. Our content/style annotations are also available there as a csv file. The original
PubMed data are openly available for bulk download here:
https://pubmed.ncbi.nlm.nih.gov/download.

arXiv preprint

Xuechunzi Bai, Angelina Wang, Ilia Sucholutsky, and
Thomas L Griffiths. Measuring implicit bias in explicitly unbiased large language models. arXiv preprint
arXiv:2402.04105, 2024.
Emily M Bender, Timnit Gebru, Angelina McMillan-Major,
and Shmargaret Shmitchell. On the dangers of stochastic
parrots: Can language models be too big? In Proceedings
of the 2021 ACM Conference on Fairness, Accountability,
and Transparency, pages 610–623, 2021.

Author contributions

Violeta Berdejo-Espinola and Tatsuya Amano. AI tools can
improve equity in science. Science, 379(6636):991–991,
2023.

Conceived and designed the experiments: all authors. Performed the experiments: DK. Analyzed the data: DK.
Contributed materials/analysis tools: DK, RGM. Wrote
the paper: all authors.

Steven Bird, Ewan Klein, and Edward Loper. Natural
language processing with Python: analyzing text with the
natural language toolkit. O’Reilly Media, Inc., 2009.
Yuri Bizzoni, Stefania Degaetano-Ortlieb, Peter
Fankhauser, and Elke Teich. Linguistic variation
and change in 250 years of English scientific writing: A
data-driven approach. Frontiers in Artificial Intelligence,
3:73, 2020.

Acknowledgements
This work was conceived at the Dagstuhl seminar 24122
supported by the Leibniz Center for Informatics. This
work was funded by the Deutsche Forschungsgemeinschaft
(KO6282/2-1) and the Gemeinnützige Hertie-Stiftung. The
authors thank the International Max Planck Research
School for Intelligent Systems (IMPRS-IS) for supporting RGM. DK is a member of the Germany’s Excellence
cluster 2064 “Machine Learning — New Perspectives for
Science” (EXC 390727645). EÁH’s work is supported by
NSF CAREER Grant No IIS-1943506. We thank The
Economist coverage for inspiring us to use stacked bars in
Figure 3.

Cameron Blevins and Lincoln Mullen. Jane, John... Leslie?
A historical method for algorithmic gender prediction.
DHQ: Digital Humanities Quarterly, 9(3):000223, 2015.
Vladimir Bochkarev, Valery Solovyev, and Søren Wichmann. Universals versus historical contingencies in lexical evolution. Journal of The Royal Society Interface,
11(101):20140841, 2014.
Sebastian Borgeaud, Arthur Mensch, Jordan Hoffmann,
Trevor Cai, Eliza Rutherford, Katie Millican, George Bm
Van Den Driessche, Jean-Baptiste Lespiau, Bogdan
Damoc, Aidan Clark, et al. Improving language models by retrieving from trillions of tokens. In International conference on machine learning, pages 2206–2240.
PMLR, 2022.

References
Abubakari Ahmed, Aceil Al-Khatib, Yap Boum, Humberto Debat, Alonso Gurmendi Dunkelberg, Lisa Janicke Hinchliffe, Frith Jarrad, Adam Mastroianni, Patrick
Mineault, Charlotte R Pennington, et al. The future of
academic publishing. Nature Human Behaviour, 7(7):
1021–1026, 2023.

Jeffrey Brainard. As scientists explore AI-written text,
journals hammer out policies. Science, 379(6634):740–
741, 2023.

Arslan Akram. Quantitative analysis of AI-generated texts
in academic research: A study of AI presence in arxiv
submissions using AI detection tool. arXiv preprint
arXiv:2403.13812, 2024.

Levin Brinkmann, Fabian Baumann, Jean-François Bonnefon, Maxime Derex, Thomas F Müller, Anne-Marie Nussberger, Agnieszka Czaplicka, Alberto Acerbi, Thomas L
Griffiths, Joseph Henrich, et al. Machine culture. Nature
Human Behaviour, 7(11):1855–1868, 2023.

AJ Alvero, Jinsook Lee, Alejandra Regla-Vargas, Rene
Kizilec, Thorsten Joachims, and Anthony Lising Antonio. Large language models, social demography, and
hegemony: Comparing authorship in human and synthetic text. OSF.io, 2024.

Huzi Cheng, Bin Sheng, Aaron Lee, Varun Chaudhary,
Atanas G Atanasov, Nan Liu, Yue Qiu, Tien Yin Wong,
Yih-Chung Tham, and Ying-Feng Zheng. Have AIgenerated texts from LLM infiltrated the realm of scientific writing? A large-scale analysis of preprint platforms.
bioRxiv, pages 2024–03, 2024.

Simone Astarita, Sandor Kruk, Jan Reerink, and Pablo
Gómez. Delving into the utilisation of ChatGPT in
8

Kobak et al.

Delving into LLM-assisted writing in biomedical publications

Monojit Choudhury. Generative AI has a language problem.
Nature Human Behaviour, 7(11):1802–1803, 2023.

Graham Kendall and Jaime A Teixeira da Silva. Risks
of abuse of large language models, like ChatGPT, in
scientific publishing: Authorship, predatory publishing,
and paper mills. Learned Publishing, 37(1):55–62, 2024.

Heather Desaire, Aleesa E Chua, Madeline Isom, Romana
Jarosova, and David Hua. Distinguishing academic science writing from humans or chatgpt with over 99%
accuracy using off-the-shelf machine learning tools. Cell
Reports Physical Science, 4(6), 2023.

Yekyung Kim, Yapei Chang, Marzena Karpinska, Aparna
Garimella, Varun Manjunatha, Kyle Lo, Tanya Goyal,
and Mohit Iyyer. FABLES: Evaluating faithfulness and
content selection in book-length summarization. arXiv
preprint arXiv:2404.01261, 2024.

Jordan Dworkin, Perry Zurn, and Danielle S Bassett. (in)
citing action to realize an equitable future. Neuron, 106
(6):890–894, 2020.

Teddy Lazebnik and Ariel Rosenfeld. Detecting LLMassisted writing in scientific communication: Are we
there yet? arXiv preprint arXiv:2401.16807, 2024.

Mingmeng Geng and Roberto Trotta. Is ChatGPT transforming academics’ writing style? Next Generation of
AI Safety Workshop at ICML 2024, 2024.

Patrick Lewis, Ethan Perez, Aleksandra Piktus, Fabio
Petroni, Vladimir Karpukhin, Naman Goyal, Heinrich
Küttler, Mike Lewis, Wen-tau Yih, Tim Rocktäschel,
et al. Retrieval-augmented generation for knowledgeintensive NLP tasks. Advances in Neural Information
Processing Systems, 33:9459–9474, 2020.

Rita González-Márquez, Luca Schmidt, Benjamin M
Schmidt, Philipp Berens, and Dmitry Kobak. The landscape of biomedical research. Patterns, 2024.
Andrew Gray. ChatGPT “contamination”: estimating the
prevalence of LLMs in the scholarly literature. arXiv
preprint arXiv:2403.16887, 2024.

Weixin Liang, Zachary Izzo, Yaohui Zhang, Haley Lepp,
Hancheng Cao, Xuandong Zhao, Lingjiao Chen, Haotian
Ye, Sheng Liu, Zhi Huang, et al. Monitoring AI-modified
content at scale: A case study on the impact of ChatGPT
on AI conference peer reviews. Forty-first International
Conference on Machine Learning, 2024a.

Yu Gu, Robert Tinn, Hao Cheng, Michael Lucas, Naoto
Usuyama, Xiaodong Liu, Tristan Naumann, Jianfeng
Gao, and Hoifung Poon. Domain-specific language model
pretraining for biomedical natural language processing. ACM Transactions on Computing for Healthcare
(HEALTH), 3(1):1–23, 2021.

Weixin Liang, Yaohui Zhang, Zhengxuan Wu, Haley Lepp,
Wenlong Ji, Xuandong Zhao, Hancheng Cao, Sheng
Liu, Siyu He, Zhi Huang, et al. Mapping the increasing use of LLMs in scientific papers. arXiv preprint
arXiv:2404.01268, 2024b.

David Hall, Dan Jurafsky, and Christopher D Manning.
Studying the history of ideas using topic models. In Proceedings of the 2008 Conference on Empirical Methods
in Natural Language Processing, pages 363–371, 2008.

Grace W Lindsay. LLMs are not ready for editorial work.
Nature Human Behaviour, 7(11):1814–1815, 2023.
Jialin Liu and Yi Bu. Towards the relationship between AIGC in manuscript writing and author profiles: evidence from preprints in LLMs. arXiv preprint
arXiv:2404.15799, 2024.

Richard Heersmink. Use of large language models might
affect our cognitive skills. Nature Human Behaviour,
pages 1–2, 2024.
Nazrul Islam, Vladimir M Shkolnikov, Rolando J Acosta,
Ilya Klimkin, Ichiro Kawachi, Rafael A Irizarry, Gianfranco Alicandro, Kamlesh Khunti, Tom Yates, Dmitri A
Jdanov, et al. Excess deaths associated with COVID-19
pandemic in 2020: age and sex disaggregated time series
analysis in 29 high income countries. bmj, 373, 2021.

Kentaro Matsui. Delving into PubMed records: Some
terms in medical writing have drastically changed after
the arrival of ChatGPT. medRxiv, pages 2024–05, 2024.
R Thomas McCoy, Paul Smolensky, Tal Linzen, Jianfeng
Gao, and Asli Celikyilmaz. How much do language models copy from their training data? Evaluating linguistic
novelty in text generation using RAVEN. Transactions
of the Association for Computational Linguistics, 11:
652–670, 2023.

Ziwei Ji, Nayeon Lee, Rita Frieske, Tiezheng Yu, Dan Su,
Yan Xu, Etsuko Ishii, Ye Jin Bang, Andrea Madotto,
and Pascale Fung. Survey of hallucination in natural
language generation. ACM Computing Surveys, 55(12):
1–38, 2023.

Brent Mittelstadt, Sandra Wachter, and Chris Russell. To
protect science, we must use LLMs as zero-shot translators. Nature Human Behaviour, 7(11):1830–1832, 2023.

Jocelyn Kaiser. Funding agencies say no to AI peer review.
Science, 381(6655):261, 2023.

William Msemburi, Ariel Karlinsky, Victoria Knutson,
Serge Aleshin-Guendel, Somnath Chatterji, and Jon
Wakefield. The WHO estimates of excess mortality associated with the COVID-19 pandemic. Nature, 613(7942):
130–137, 2023.

Ariel Karlinsky and Dmitry Kobak. Tracking excess mortality across countries during the COVID-19 pandemic
with the World Mortality Dataset. eLife, 10:e69336,
2021.
9

Kobak et al.

Delving into LLM-assisted writing in biomedical publications

Ryosuke Nakadai, Yo Nakawake, and Shota Shibasaki. AI
language tools risk scientific diversity and innovation.
Nature Human Behaviour, 7(11):1804–1805, 2023.

William H Walters and Esther Isabelle Wilder. Fabrication
and errors in the bibliographic citations generated by
ChatGPT. Scientific Reports, 13(1):14045, 2023.

Roberto Navigli, Simone Conia, and Björn Ross. Biases in
large language models: origins, inventory, and discussion.
ACM Journal of Data and Information Quality, 15(2):
1–21, 2023.

Hiromu Yakura, Ezequiel Lopez-Lopez, Levin Brinkmann,
Ignacio Serna, Prateek Gupta, and Iyad Rahwan. Empirical evidence of Large Language Model’s influence
on human spoken communication. arXiv preprint
arXiv:2409.01754, 2024.

Vishakh Padmakumar and He He. Does writing with language models reduce content diversity? arXiv preprint
arXiv:2309.05196, 2023.

Tianyi Zhang, Faisal Ladhak, Esin Durmus, Percy Liang,
Kathleen McKeown, and Tatsunori B Hashimoto. Benchmarking large language models for news summarization.
Transactions of the Association for Computational Linguistics, 12:39–57, 2024.

Fabian Pedregosa, Gaël Varoquaux, Alexandre Gramfort,
Vincent Michel, Bertrand Thirion, Olivier Grisel, Mathieu Blondel, Peter Prettenhofer, Ron Weiss, Vincent
Dubourg, et al. Scikit-learn: Machine learning in Python.
The Journal of Machine Learning Research, 12:2825–
2830, 2011.

Yue Zhang, Yafu Li, Leyang Cui, Deng Cai, Lemao Liu,
Tingchen Fu, Xinting Huang, Enbo Zhao, Yu Zhang,
Yulong Chen, et al. Siren’s song in the AI ocean: a
survey on hallucination in large language models. arXiv
preprint arXiv:2309.01219, 2023.

Pablo Picazo-Sanchez and Lara Ortiz-Martin. Analysing
the impact of ChatGPT in research. Applied Intelligence,
pages 1–17, 2024.

Haoyi Zheng and Huichun Zhan. ChatGPT in scientific
writing: a cautionary tale. The American Journal of
Medicine, 136(8):725–726, 2023.

Retraction Watch.
Hindawi shuttering four journals overrun by paper mills, 2023.
URL
https://web.archive.org/web/20230513163806/
https://retractionwatch.com/2023/05/02/
hindawi-shuttering-four-journals-overrun-by-paper-mills/.
Chris Stokel-Walker. ChatGPT listed as author on research
papers: many scientists disapprove. Nature, 613:620–621,
2023.
Liyan Tang, Igor Shalyminov, Amy Wing-mei Wong, Jon
Burnsky, Jake W Vincent, Yu’an Yang, Siffi Singh, Song
Feng, Hwanjun Song, Hang Su, et al. TofuEval: Evaluating hallucinations of llms on topic-focused dialogue
summarization. arXiv preprint arXiv:2402.13249, 2024a.
Ruixiang Tang, Yu-Neng Chuang, and Xia Hu. The science
of detecting LLM-generated text. Communications of
the ACM, 67(4):50–59, 2024b.
H Holden Thorp. ChatGPT is fun, but not an author,
2023.
Laurens Van der Maaten and Geoffrey Hinton. Visualizing
data using t-SNE. Journal of Machine Learning Research,
9(11), 2008.
Richard Van Noorden and Jeffrey M Perkel. AI and science:
what 1,600 researchers think. Nature, 621(7980):672–675,
2023.
Dave Van Veen, Cara Van Uden, Louis Blankemeier, JeanBenoit Delbrouck, Asad Aali, Christian Bluethgen, Anuj
Pareek, Malgorzata Polacin, Eduardo Pontes Reis, Anna
Seehofnerová, et al. Adapted large language models can
outperform medical experts in clinical text summarization. Nature Medicine, pages 1–9, 2024.
10

Kobak et al.

Delving into LLM-assisted writing in biomedical publications

Supplementary Figures
0.05
Frequency gap between 2013 and 2011

10

2

1

gabaa
cmax
lncrnas
suvmax
10

0

10

2

10

10

10

4

10

3

2

10
Frequency in 2013

10

1

10

0.03
0.02
0.01

10

3

10
Frequency in 2013

2

10

1

10

0

10

3

10
Frequency in 2014

2

10

1

10

0

0.05

1

blactx kcat
ptrend
gabaa
gabab
synonymy
vmax
cmax
0

10

0.04

0.00
4
10

0

Frequency gap between 2014 and 2012

Frequency ratio between 2014 and 2012

Frequency ratio between 2013 and 2011

10

4

10

3

2

10
Frequency in 2014

10

1

10

0

0.04
0.03
0.02
0.01
0.00
4
10

Figure S1: Excess words in 2013 and 2014. See Figure 2 for explanations.

11

Kobak et al.

0.05

1

Frequency gap between 2015 and 2013

10

2

ebola
perovskites
leone
miseq https
sierra crispr

0

10

2

10

10

4

10

3

2

10
Frequency in 2015

10

1

10

mitogenome
pembrolizumab
nivolumab
cfdna
rrnas
isrctn
trna
0

10

2

10

4

10

3

2

10
Frequency in 2016

10

1

10

1

efsa
convolutional
psma microcephaly
noteworthy

10

3

10
Frequency in 2015

2

10

1

10

0

10

3

10
Frequency in 2016

2

10

1

10

0

10

3

10
Frequency in 2017

2

10

1

10

0

0.04
0.03
0.02
0.01

4

10

3

0.04
0.03
0.02
0.01

background

0

10

0.01

0.05
zika

10

0.02

0.00
4
10

0

zikv

10

0.03

0.05

1

10

0.04

0.00
4
10

0

Frequency gap between 2016 and 2014

10

Frequency gap between 2017 and 2015

Frequency ratio between 2017 and 2015

Frequency ratio between 2016 and 2014

Frequency ratio between 2015 and 2013

10

Delving into LLM-assisted writing in biomedical publications

2

10
Frequency in 2017

10

1

10

0

0.00
4
10

Figure S2: Excess words in 2015–2017. See Figure 2 for explanations. Note that the excess word mitogenome (2016) is not shown
in Figure 3a because it was mostly used in a single journal (Mitochondrial DNA) and so we considered it not representative of the
entire biomedical literature.

12

Kobak et al.

1

cnns

10

0

10

2

10

Frequency gap between 2018 and 2016

0.05

10

4

circrnas

10

3

convolutional
noteworthy

2

10
Frequency in 2018

10

1

10

adversarial
icis
sponging
heterogenous
cerna
0

10

2

10

4

10

3

2

10
Frequency in 2019

10

1

10

wuhan

1

quarantine
declared outbreak
crisis

amid

respiratory

0

10

0.01

10

3

10
Frequency in 2018

2

10

1

10

0

10

3

10
Frequency in 2019

2

10

1

10

0

coronavirus

disease

10

0

0.04
0.03
0.02
0.01

0.05

pandemic

10

0.02

0.00
4
10

0

sars
coronavirus

10

0.03

0.05

1

10

0.04

0.00
4
10

0

Frequency gap between 2019 and 2017

10

2

Frequency gap between 2020 and 2018

Frequency ratio between 2020 and 2018

Frequency ratio between 2019 and 2017

Frequency ratio between 2018 and 2016

10

Delving into LLM-assisted writing in biomedical publications

4

10

3

2

10
Frequency in 2020

10

1

10

0

0.04
0.03
0.02

sars
0.01
0.00
4
10

10

3

2

10
Frequency in 2020

Figure S3: Excess words in 2018–2020. See Figure 2 for explanations.

13

patients

severe

10

1

Kobak et al.

medrxiv

lockdowns

ncov
mpro

10

remdesivir

quarantined
seir

1

lockdown

sars

0.05

covid

coronavirus
pandemic

distancing

Frequency gap between 2021 and 2019

2

pandemics
coronaviruses
wuhan

nucleocapsid
outbreak
crisis

swab

10

0

10

2

10

4

10

3

respiratory
online severe

2

10
Frequency in 2021

10

1

10

Frequency gap between 2022 and 2020

pfizer
1

astrazeneca
waning booster
transformer
vaccinated
vaccinations
vaccination
hesitant
supplementary
10

0

10

2

10

4

10

3

2

10
Frequency in 2022

10

1

10

1

alphafold
transformer
intricate
holds
0

10

coronavirus
sars
0.02

severe
respiratory
acute

0.01

10

3

2

10
Frequency in 2021

disease
patients
during

10

1

10

0

10

0

4

10

3

10

0

0.04
0.03
study
0.02
research

0.01

10

3

2

10
Frequency in 2022

10

between

1

were

0.05

cuproptosis

omicron

10

0.03

0.00
4
10

0

monkeypox

10

pandemic

0.05
biontech

10

covid

0.04

0.00
4
10

0

Frequency gap between 2023 and 2021

Frequency ratio between 2023 and 2021

Frequency ratio between 2022 and 2020

Frequency ratio between 2021 and 2019

10

Delving into LLM-assisted writing in biomedical publications

2

10
Frequency in 2023

10

1

10

0

0.04
0.03
0.02
into

0.01
0.00
4
10

10

3

2

10
Frequency in 2023

Figure S4: Excess words in 2021–2023. See Figure 2 for explanations.

14

10

1

Kobak et al.

Delving into LLM-assisted writing in biomedical publications

b

content words
style words
other

nouns
verbs
adjectives
other

s

400

pt
atg
ch

booster
omicron

100

sars

200

0

covid

de

lve

300

202

Excess words (unique lemmas)

a 500

4

2

202

0

202

8

202

6

201

4

201

201

4
202

2

8

202

6

201

201

201

4

0

Figure S5: The same as Figure 3 but showing the number of unique lemmas of excess words, instead of the number of excess
words. This counts delve, delves, delving, and delved (or mask and masks) only once.

accentuates, acknowledges, acknowledging, addresses, adept, adhered, adhering, advancement,
advancements, advancing, advocates, advocating, affirming, afflicted, aiding, akin, align,
aligning, aligns, alongside, amidst, assessments, attains, attributed, augmenting, avenue, avenues,
bolster, bolstered, bolstering, broader, burgeoning, capabilities, capitalizing, categorized,
categorizes, categorizing, combating, commendable, compelling, complicates, complicating,
comprehending, comprising, consequently, consolidates, contributing, conversely, correlating,
crafted, crafting, culminating, customizing, delineates, delve, delved, delves, delving,
demonstrating, dependability, dependable, detailing, detrimentally, diminishes, diminishing,
discern, discerned, discernible, discerning, displaying, disrupts, distinctions, distinctive,
elevate, elevates, elevating, elucidate, elucidates, elucidating, embracing, emerges, emphasises,
emphasising, emphasize, emphasizes, emphasizing, employing, employs, empowers, emulating,
emulation, enabling, encapsulates, encompass, encompassed, encompasses, encompassing, endeavors,
endeavours, enduring, enhancements, enhances, ensuring, equipping, escalating, evaluates, evolving,
exacerbating, examines, exceeding, excels, exceptional, exceptionally, exerting, exhibiting,
exhibits, expedite, expediting, exploration, explores, facilitated, facilitates, facilitating,
featuring, formidable, fostering, fosters, foundational, furnish, garnered, garnering, gauged,
grappling, groundbreaking, groundwork, harness, harnesses, harnessing, heighten, heightened,
hinder, hinges, hinting, hold, holds, illuminates, illuminating, imbalances, impacting, impede,
impeding, imperative, impressive, inadequately, incorporates, incorporating, influencing, inherent,
initially, innovative, inquiries, integrates, integrating, integration, interconnectedness,
interplay, intricacies, intricate, intricately, introduces, invaluable, investigates, involves,
juxtaposed, leverages, leveraging, maintaining, merges, methodologies, meticulous, meticulously,
multifaceted, necessitate, necessitates, necessitating, necessity, notable, noteworthy, nuanced,
nuances, offering, optimizing, orchestrating, outlines, overlook, overlooking, paving, persist,
pinpoint, pinpointed, pinpointing, pioneering, pioneers, pivotal, poised, pose, posed, poses,
posing, predominantly, preserving, pressing, promise, pronounced, propelling, realm, realms,
recognizing, refine, refines, refining, remarkable, renowned, revealing, reveals, revolutionize,
revolutionizing, revolves, scrutinize, scrutinized, scrutinizing, seamless, seamlessly, seeks,
serves, serving, shaping, shedding, showcased, showcases, showcasing, signifying, solidify,
spanned, spanning, spurred, stands, stemming, strategically, streamline, streamlined, streamlines,
streamlining, struggle, substantiated, substantiates, surged, surmount, surpass, surpassed,
surpasses, surpassing, swift, swiftly, thorough, transformative, typically, ultimately, uncharted,
uncovering, underexplored, underscore, underscored, underscores, underscoring, unexplored,
unlocking, unparalleled, unraveling, unveil, unveiled, unveiling, unveils, uphold, upholding,
urging, utilizes, varying, versatility, warranting, yielding
Figure S6: All 291 excess style words in 2024 with frequency below 0.02, see Figure 4.

15

Delving into LLM-assisted writing in biomedical publications

Field

Country

Year

LLM usage

2024

0.50

2023

0.25

2022

0.00

Delta

Kobak et al.

Figure S7: A 2D visualisation of all 4 109 080 abstracts from 2022 to 2024. Following González-Márquez et al. (2024), we used
the [SEP] token of the pre-trained PubMedBERT model (Gu et al., 2021) to obtain 768-dimensional vector representation of each
abstract, and then used t-SNE (Van der Maaten and Hinton, 2008) to visualize the results in 2D. Top left: colored by field. Labels
are positioned at the peak density of each field. Top right: colored by the affiliation country. Bottom left: colored by publication
year. Bottom right: colored by local LLM usage. The local LLM usage was defined for each paper based on its nearest neighbors
in 2D. Within this local neighborhood, we computed ∆rare and ∆common (see main text for details): For the 100 neighboring 2022
abstracts (and for the 100 neighboring 2024 abstracts), we found the fraction of abstracts containing at least one of the rare (and
at least one of the common) excess words. Taking the difference between years yielded ∆rare and ∆common , which we averaged to
obtain the final ∆ value. This was done separately for each of the embedded abstracts. Note that the regions with high ∆ do not
consist of only 2024 papers (third panel), but rather of a mix of 2022–2024 papers. This means that our embedding model does
not group abstracts based on LLM-associated keywords, but rather by topic. Black circle in all panels highlights one example area
with ∆ ≈ 0.50; it consists of ∼400 papers on deep-learning-based object detection, with predominantly Chinese affiliations (83.4%)
and with the majority published in Sensors (56.3%). Note: a cluster of papers from 2022 (dark blue in the lower-left panel) to the
lower-right of the circle contains papers with predominantly Chinese affiliations (79.9%), with many (48.7%) coming from the four
journals from the Hindawi publisher that were all shut down in 2023 as “heavily compromised by paper mills” (Retraction Watch,
2023); 28.8% of the papers in this island have been retracted.

16

