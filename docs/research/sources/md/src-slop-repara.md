                                            Revisiting the Robustness of Watermarking to Paraphrasing Attacks

                                                              Saksham Rastogi                                        Danish Pruthi
                                                          Indian Institute of Science                          Indian Institute of Science
                                                               Bengaluru, India                                     Bengaluru, India
                                                              iitdsaksham@gmail.com                                  danishp@iisc.ac.in




                                                                Abstract                                 can be verified by running a statistical test. For
                                                                                                         watermarking to be effective, the implanted signal
                                            Amidst rising concerns about the internet be-                should be easy to detect and hard to remove. Unsur-
                                            ing proliferated with content generated from




arXiv:2411.05277v1 [cs.CR] 8 Nov 2024
                                                                                                         prisingly, there has been considerable discussion
                                            language models (LMs), watermarking is seen
                                                                                                         about the robustness of watermarking approaches
                                            as a principled way to certify whether text was
                                            generated from a model. Many recent water-                   against paraphrasing attacks (Krishna et al., 2023;
                                            marking techniques slightly modify the out-                  Kirchenbauer et al., 2023b).
                                            put probabilities of LMs to embed a signal in                   There exist different ways of choosing tokens in
                                            the generated output that can later be detected.             the green list and the extent to which they should
                                            Since early proposals for text watermarking,                 be boosted. These approaches offer varying levels
                                            questions about their robustness to paraphras-               of robustness against paraphrasing. The original
                                            ing have been prominently discussed. Lately,
                                                                                                         paper (Kirchenbauer et al., 2023a) recommends
                                            some techniques are deliberately designed and
                                            claimed to be robust to paraphrasing. However,               pseudo-randomly selecting a different set of green
                                            such watermarking schemes do not adequately                  tokens at every timestep based on a hash of the last
                                            account for the ease with which they can be                  k tokens. The authors note that higher values of k
                                            reverse-engineered. We show that with access                 would render the watermarking scheme ineffective,
                                            to only a limited number of generations from a               as any changes to a token would disrupt the green
                                            black-box watermarked model, we can drasti-                  lists for the next k timesteps, and therefore suggest
                                            cally increase the effectiveness of paraphrasing             using the last one or two tokens (k = 1 or 2).
                                            attacks to evade watermark detection, thereby
                                                                                                         A recent study (Zhao et al., 2023) argues that “a
                                            rendering the watermark ineffective.1
                                                                                                         consistent green list is the most robust choice,” as
                                        1    Introduction                                                any modifications to the input text have no effect
                                                                                                         whatsoever on the (fixed) green list. Relatedly, Liu
                                        Given the remarkable fluency and relevance with                  et al. (2024) propose a “semantic-invariant robust”
                                        which language models (LMs) respond to varied                    watermarking (SIR) which is designed to produce
                                        queries, it is challenging for humans to distinguish             similar green lists for semantically-similar contexts
                                        language model outputs from human-written text.                  and is touted to be robust to paraphrasing.
                                        Past studies note that human performance in mak-                    In this ongoing debate, our work highlights just
                                        ing such a distinction is close to that of random                how easy it is to decipher the green list for both
                                        chance (Gehrmann et al., 2019; Brown et al., 2020).              the semantic-invariant watermarking scheme (Liu
                                        In response, watermarking language models is seen                et al., 2024) and watermarking with consistent
                                        to be a principled way to certify whether a piece of             green list (Zhao et al., 2023). While a recent con-
                                        text was generated by a model.                                   temporaneous study (Jovanović et al., 2024) corrob-
                                           A prominent watermarking approach works by                    orates that watermarking with a fixed green list can
                                        implanting a signal during decoding, wherein                     be easily reverse-engineered, we show that similar
                                        a certain set of tokens (aka a green list) is                    results also hold for semantic-invariant watermark-
                                        boosted (Kirchenbauer et al., 2023a). This sig-                  ing scheme from Liu et al. (2024). For both these
                                        nal, albeit imperceptible to an unsuspecting reader,             watermarking schemes, with just 200K tokens of
                                          1
                                                                                                         watermarked output, we can predict green lists with
                                            Data and code to replicate our evaluation is available at:
                                        https://github.com/codeboy5/revisiting-                          over 0.8 F1 score. This knowledge of green lists
                                        watermark-robustness                                             can be exploited while paraphrasing to launch at-
tacks that cause the detection rates to plummet               method. Another study (Kirchenbauer et al.,
below 10%, rendering the watermark ineffective.               2023b) investigates the reliability of watermarks
   Overall, our findings suggest that one should              across different paraphrasing models and suggests
consider the possibility of reverse-engineering the           that the reliability of watermarking should be dis-
watermarking scheme, when discussing its robust-              cussed in terms of the length of the available in-
ness to paraphrasing attacks. Our work also raises            put. The study concludes that watermarking is
potential concerns about the generalization of wa-            extremely reliable for longer texts.
termarking algorithms that use machine learning
models to generate the watermarking signal.                   3       Methods

2   Background                                                We study the robustness of watermarking ap-
                                                              proaches against paraphrasing attacks. Unlike prior
A prominent approach to watermarking is to com-               attacks (Krishna et al., 2023; Kirchenbauer et al.,
pute watermarking logits that are added to log-               2023b), we first attempt to decipher the tokens in
its generated by a language model at each gen-                the green list and then incorporate that knowledge
eration step. Formally, for a language model M                in existing paraphrasing attacks.
with vocabulary V , and a prefix comprising tokens
w1 , w2 , . . . , wn , the scheme involves first comput-      3.1      Estimating Green Lists
ing the logits M(w1 . . . , wn ) = (l1 , . . . , l|V | ) of
the language model that would ordinarily be used              We assume access to only generations from the wa-
to predict the subsequent token. As per (Kirchen-             termarked model, with no access to model weights
bauer et al., 2023a), the last k tokens, wn−k+1 to            or its tokenizer. To decipher the green list, we use
wn , are then fed to a psuedo-random function F               a simple counting-based algorithm similar to the
to partition V into a green list G and a red list R           ones used in prior work (Zhao et al., 2023; Sada-
such that |G| + |R| = |V |. Finally, the logits cor-          sivan et al., 2024). Specifically, we compare the
responding to the tokens in the green list, G, are            relative frequencies of tokens in a corpus generated
boosted by δ (δ > 0). The watermark can then                  by the watermarked model against their relative
be detected through a one-proportion z-test on the            frequencies in a corpus of human-written text. To-
fraction of green tokens in the generated text.               kens that exhibit a higher relative frequency in the
   A recent study (Zhao et al., 2023) makes a case            watermarked corpus compared to the reference cor-
for using a fixed green list (where the partitioning          pus are classified as green tokens. We present the
function, F , does not depend on the context) to              detailed algorithm in Appendix A.
confer robustness to paraphrasing attacks. The                   This approach is similar to the one proposed in
underlying intuition is that any changes in the               a contemporaneous work (Jovanović et al., 2024),
text will not disrupt the constant green list. To             where for each token, they compute two conditional
counter paraphrasing attacks, another recent pro-             probabilities: probability of a token given its pre-
posal (Liu et al., 2024) is to train a model, W,              ceding context in a watermarked corpus and the
to output watermarking logits using the context:              same probability in a base corpus. They investigate
W(w1 . . . , wn ) = (δ1 , . . . , δ|V | ). This model, W,     two scenarios for obtaining the base corpus: using
is designed such that similar contexts yield simi-            a non-watermarked version of the same language
lar watermarking logits. This property is supposed            model or using a different language model as a
to make models robust to paraphrasing. Further,               proxy for the base distribution. In contrast, our
diverse contexts are supposed to yield different              approach does not require access to the unwater-
watermarking logits, thus making it hard to reverse-          marked language model for the base distribution;
engineer the green list—this is not true in practice,         instead, we derive our base distribution from the
as we show later in our experiments (§4.2).                   OpenWebText corpus.2 Furthermore, our approach
                                                              assigns binary scores of 0 and 1 for tokens in the
Paraphrasing Attacks. Krishna et al. (2023)                   red and green lists, respectively. Please note that
introduce a controllable paraphraser and launch               the green list once estimated using the algorithm
paraphrasing attacks on various text detectors.
                                                                  2
Their findings indicate that although paraphras-                   To demonstrate the robustness of our algorithm across
                                                              different base distributions, we present additional results in
ing reduces the effectiveness of most AI-generated            the appendix, where we estimate the green list using the Real-
text detectors, watermarking is the most resilient            NewsLike subset of the C4 dataset (Raffel et al., 2020).
can be used to launch paraphrasing attacks on a
variety of downstream datasets (details in §4.1).

A note about metrics: Prior work relies on F1
score to evaluate the correctness of predicting the
green list. However, this metric assumes equal
importance for all tokens and fails to account for
the fact that natural language follows a Zipf’s law,
wherein the frequency of a word is inversely pro-
portional to its rank in the list (sorted in decreasing
order of word frequencies). While it may seem like
a minor technicality, we show that the traditional F1
score overestimates the security of watermarking.         Figure 1: We show that with a limited amount of gener-
   To address this limitation, we suggest using a         ated tokens, we can achieve a high F1 score for predict-
generation-based F1 score that computes the F1            ing the green lists of two watermarking schemes.
score for classifying tokens into green or red list
for each token in text generated from watermarked
models. This small change incorporates the relative       boost the logits for green tokens) for all results pre-
frequency of each token.                                  sented in the main paper. Additional results using
                                                          the Pythia model and other watermark hyperparam-
3.2    Paraphrasing with Green Lists                      eter choices are presented in Appendix B.
One can imagine that incorporating prior knowl-              To evaluate the watermarking schemes and
edge about green lists should be able to improve          their robustness to paraphrasing, we use 50-token
the efficiency of off-the-shelf paraphrasers to re-       prompts from Wikipedia articles (Foundation,
move the watermark signal and evade detection.            2022) to generate 200-token completions. (Note
Since many paraphrasing models are also auto-             that this dataset is different from the one used to
regressive generative models (Krishna et al., 2023;       estimate the green list.) We consider the subse-
Lewis et al., 2020; Lin et al., 2021; Witteveen and       quent 200 tokens from the Wikipedia articles as
Andrews, 2019),                                           human-written text for comparison. Additionally,
   one can introduce an inverse watermarking sig-         we present results on prompts from arXiv papers
nal into the generated text. Specifically, at every       (Cohan et al., 2018) and Booksum (Kryscinski
generation timestep, we subtract a small positive δ       et al., 2022) dataset in the Appendix (§B.3) to
from the logits corresponding to tokens predicted         demonstrate the effectiveness of our attack on gen-
to be in the green list.                                  erations using prompts from diverse domains.
                                                             The results for each attack setting are aggregated
4     Results & Discussion                                across 500 generations from the LLM. We use the
                                                          DIPPER paraphrasing model (Krishna et al., 2023)
We first share details about our setup and then dis-      and incorporate the knowledge of (estimated) green
cuss the results of paraphrasing attacks.                 list tokens (as described in §3.2). To evaluate the
                                                          detection accuracy of watermarking algorithms, we
4.1    Experimental Setup
                                                          follow prior work and measure the True Positive
We primarily consider two watermarking schemes            Rate (TPR) at a low False Positive Rate (FPR) of
that are designed and thought to be robust against        1% and 10%. The False Positive Rate is set to low
paraphrasing, namely, the semantic-invariant ro-          values to avoid falsely accusing someone of pla-
bust (SIR) watermarking (Liu et al., 2024) and            giarism. We use the P-SP metric (Wieting et al.,
watermarking with a fixed green list, which is re-        2022) to assess the semantic similarity of para-
ferred as UNIGRAM WATERMARKING in a recent study          phrases, past work considers the semantics of the
that analyzes the robustness of this approach (Zhao       paraphrase to be preserved if the P-SP value ex-
et al., 2023). We use the LLaMA-7B model (Tou-            ceeds 0.76 (Krishna et al., 2023). Additionally, we
vron et al., 2023) and apply the two watermark            assess the quality of produced text by calculating
algorithms with hyperparameters of γ = 0.5 (frac-         the perplexity (PPL) using LLaMA-13B, which we
tion of green tokens) and δ = 2.0 (value used to          consider as an oracle model.
                   (a) in-domain samples                                 (b) out-of-domain samples

Figure 2: For SIR watermarking, we depict the cosine similarity of the context embeddings (x-axis) vs the cosine
similarity of the watermarking logits (y-axis). For in-domain samples, similar contexts produce similar watermarking
logits and dissimilar ones produce different logits, however, this is not the case for out-of-domain samples.


4.2   Results                                               presence in green or red list is hard to predict—
                                                            which (by definition) occur infrequently in practi-
We show that with just as few as 200K tokens, we
                                                            cal application. However, tokens that are actually
can accurately predict whether a token belongs
                                                            generated can be predicted far more accurately, as
to green list (Figure 1). It may be unsurprising
                                                            can be clearly seen through about a 50% higher
that one can decipher the fixed green list used in
                                                            generation-based F1 score in Figure 1.
the UNIGRAM WATERMARKING, as also documented
                                                               Finally, we present results showing how the
by Jovanović et al. (2024). However, is notewor-
                                                            two watermarking schemes hold up against para-
thy and surprising that even semantic-invariant wa-
                                                            phrasing attacks (Table 1). We notice that the de-
termarking (SIR) scheme, which dynamically pro-
                                                            fault DIPPER attack reduces the performance of
duces a green list (based on the embeddings of the
                                                            both watermarking schemes. For FPR of 1%, it
context) is just as vulnerable.
                                                            brings down the TPR to 88% (from 99.3%) for
   While the SIR approach aspires to produce sim-           UNIGRAM-WATERMARK and to 45.5% (from 93.3%)
ilar watermarking logits for similar contexts and           for SIR. When we empower the attack with the
dissimilar ones for dissimilar contexts, we discover        knowledge of (estimated) green lists, the TPR val-
that this is not the case in practice. In Figure 2, we      ues plummet to below 10%, rendering the water-
plot the cosine similarity of the context embeddings        marking schemes unusable. Across all setups, we
vs the cosine similarity of the watermarking log-           confirm that the quality of LMs (measured through
its. Interestingly, we notice that the aspired notion       PPL) and the semantic meaning of paraphrases
of producing similar watermarking logits for only           (evaluated via P-SP scores) is largely preserved.
similar contexts holds true only for in-domain sam-         Interestingly, our attack is slightly less effective for
ples and breaks for out-of-domain (OOD) samples.            SIR than UNIGRAM-WATERMARK as our estimates for
For OOD samples, the produced watermarking log-             green lists are less accurate for SIR.
its are highly similar regardless of the similarity
in contexts (Figure 2b), suggesting that the green          A Note about Adaptive Text Watermark. Just
lists in SIR are not as dynamic as previously be-           recently, an approach called Adaptive Text Water-
lieved and are susceptible to be deciphered. Our            mark (ATW) was proposed, aiming to generate
findings suggest that other (future) watermarking           high-quality text while maintaining robustness, se-
algorithms that use machine learning to generate            curity, and detectability (Liu and Bu, 2024). Con-
the watermarking logits might suffer from similar           ceptually similar to SIR, Adaptive Text Watermark
generalization concerns.                                    generates a logit scaling vector (v) based on the
   From Figure 1, we can also observe that the              semantic embeddings of previously generated text.
vanilla F1 scores present an overly optimistic pic-         The watermark is added to the LLM logits by pro-
ture about the security of watermarking approaches.         portionally scaling the original logits by a factor
As discussed in §3.2, the vanilla F1 metric weighs          of (1 + δ.v), where δ > 0 controls the watermark
in all tokens uniformly. This approach fails to             strength. We find that while our attack strategy
account for the long tail of rare tokens—whose              can significantly reduce the detection rate of ATW
                                 UNIGRAM-WATERMARK                                      SIR
                     TPR @         TPR @                            TPR @         TPR @
    Attack                                     P-SP       PPL                                 P-SP       PPL
                     1% FPR       10% FPR                           1% FPR       10% FPR
    No Attack        99.3±0.7       100.0       1.00    14.5±1.0    93.3±0.0     98.8±0.1      1.00    12.8±0.8
    DIPPER (L20)     88.7±2.4      98.0±0.5     0.95    11.3±0.7    45.5±0.9     82.7±4.1      0.94    10.1±0.6
    DIPPER (L60)     62.8±2.2      92.1±0.7     0.90    10.5±0.7    24.0±0.5     62.3±2.4      0.90     9.6±0.4
    Ours (L20)       3.2±0.8 ↓    13.4±2.5 ↓    0.87    11.6±1.0    7.3±2.1 ↓   20.3±5.5 ↓     0.88    10.6±0.5
    Ours (L60)       0.2±0.2 ↓    1.9±0.7 ↓     0.78    11.1±1.1    3.8±0.8 ↓   10.2±3.1 ↓     0.81    10.2±0.8

Table 1: We compare the detection rates of UNIGRAM-WATERMARK and SIR against paraphrasing attacks. We use two
settings of the paraphrasing model, DIPPER, with lexical diversities (LD) of 20 and 60; higher LD implies stronger
attack. Our attack involves modifying DIPPER with the estimated knowledge of the green list (details in §3.2). We
report the median P-SP & PPL values.


by about 10% (Table 5), it is considerably more            large language model for generating paraphrases.
robust than the other two approaches. Further anal-
ysis reveals that unlike SIR, the semantic mapping         Acknowledgements
module of ATW (that converts embeddings of pre-            We thank the anonymous reviewers for their con-
fixes to logits) generalizes better for out-of-domain      tructive feedback. We are also grateful to Anirudh
distribituions. This result suggests that semantics-       Ajith for his feedback. DP acknowledges Adobe
based watermarking may be a viable alternate to de-        Inc., Google Research, Schmidt Sciences, National
fend against paraphrasing attacks, however, we sug-        Payments Corporations of India (NPCI) and Pratik-
gest practitioners to confirm whether such learning-       sha Trust for supporting his group’s research.
based approaches generalize to OOD domains.

5     Conclusion                                           References
We analyze watermarking schemes believed to be             Scott Aaronson. 2023. ‘reform’ ai alignment with scott
specifically robust to paraphrasing and show that            aaronson. AXRP - the AI X-risk Research Podcast.
it is easy to reverse engineer these algorithms and        Stella Biderman, Hailey Schoelkopf, Quentin Gregory
launch severe paraphrasing attacks. The effective-           Anthony, Herbie Bradley, Kyle O’Brien, Eric Hal-
ness of our attacks underscores the need to account           lahan, Mohammad Aflah Khan, Shivanshu Purohit,
for the ease of reverse-engineering watermarking              USVSN Sai Prashanth, Edward Raff, Aviya Skowron,
                                                              Lintang Sutawika, and Oskar van der Wal. 2023.
schemes, when discussing its robustness to para-
                                                              Pythia: A suite for analyzing large language models
phrasing attacks. Additionally, we highlight that             across training and scaling. In International Con-
existing metrics concerning the security of water-            ference on Machine Learning, ICML 2023, 23-29
marking are overly optimistic.                               July 2023, Honolulu, Hawaii, USA, volume 202 of
                                                             Proceedings of Machine Learning Research, pages
6     Limitations                                             2397–2430. PMLR.

Our work focuses specifically on watermarking              Tom B. Brown, Benjamin Mann, Nick Ryder, Melanie
                                                             Subbiah, Jared Kaplan, Prafulla Dhariwal, Arvind
schemes proposed to be robust against paraphrasing           Neelakantan, Pranav Shyam, Girish Sastry, Amanda
attacks. Future work can focus on other schemes,             Askell, Sandhini Agarwal, Ariel Herbert-Voss,
such as (Kuditipudi et al., 2024; Aaronson, 2023),           Gretchen Krueger, Tom Henighan, Rewon Child,
which implant the watermark signal during sam-               Aditya Ramesh, Daniel M. Ziegler, Jeffrey Wu,
                                                             Clemens Winter, Christopher Hesse, Mark Chen, Eric
pling and claim to preserve the original distribu-           Sigler, Mateusz Litwin, Scott Gray, Benjamin Chess,
tions up to certain generation budgets. Another              Jack Clark, Christopher Berner, Sam McCandlish,
limitation of our work is that we do not address             Alec Radford, Ilya Sutskever, and Dario Amodei.
how effectively (ill-intentioned) humans can re-             2020. Language models are few-shot learners. In Ad-
                                                             vances in Neural Information Processing Systems 33:
move the watermark signal once they are aware of             Annual Conference on Neural Information Process-
the estimated green lists. Additionally, paraphras-          ing Systems 2020, NeurIPS 2020, December 6-12,
ing attacks require significant compute as it uses a         2020, virtual.
Arman Cohan, Franck Dernoncourt, Doo Soon Kim,                 narrative summarization. In Findings of the Associ-
  Trung Bui, Seokhwan Kim, Walter Chang, and Nazli             ation for Computational Linguistics: EMNLP 2022,
  Goharian. 2018. A discourse-aware attention model            pages 6536–6558, Abu Dhabi, United Arab Emirates.
  for abstractive summarization of long documents. In          Association for Computational Linguistics.
  Proceedings of the 2018 Conference of the North
  American Chapter of the Association for Computa-           Rohith Kuditipudi, John Thickstun, Tatsunori
  tional Linguistics: Human Language Technologies,             Hashimoto, and Percy Liang. 2024.       Robust
  Volume 2 (Short Papers), pages 615–621, New Or-              distortion-free watermarks for language models.
  leans, Louisiana. Association for Computational Lin-         Preprint, arXiv:2307.15593.
  guistics.
                                                             Mike Lewis, Marjan Ghazvininejad, Gargi Ghosh, Ar-
Wikimedia Foundation. 2022. Wikimedia downloads.               men Aghajanyan, Sida I. Wang, and Luke Zettle-
  https://dumps.wikimedia.org.                                 moyer. 2020. Pre-training via paraphrasing. In Ad-
                                                               vances in Neural Information Processing Systems 33:
Sebastian Gehrmann, Hendrik Strobelt, and Alexander           Annual Conference on Neural Information Process-
  Rush. 2019. GLTR: Statistical detection and visual-          ing Systems 2020, NeurIPS 2020, December 6-12,
  ization of generated text. In Proceedings of the 57th        2020, virtual.
  Annual Meeting of the Association for Computational
  Linguistics: System Demonstrations, pages 111–116,         Zhe Lin, Yitao Cai, and Xiaojun Wan. 2021. Towards
  Florence, Italy. Association for Computational Lin-          document-level paraphrase generation with sentence
  guistics.                                                    rewriting and reordering. In Findings of the Associ-
                                                               ation for Computational Linguistics: EMNLP 2021,
Aaron Gokaslan, Vanya Cohen, Ellie Pavlick, and Ste-           pages 1033–1044, Punta Cana, Dominican Republic.
  fanie Tellex. 2019. Openwebtext corpus. http:                Association for Computational Linguistics.
  //Skylion007.github.io/OpenWebTextCorpus.                  Aiwei Liu, Leyi Pan, Xuming Hu, Shiao Meng, and
Albert Q. Jiang, Alexandre Sablayrolles, Arthur Men-           Lijie Wen. 2024. A semantic invariant robust
  sch, Chris Bamford, Devendra Singh Chaplot, Diego            watermark for large language models. Preprint,
  de las Casas, Florian Bressand, Gianna Lengyel, Guil-        arXiv:2310.06356.
  laume Lample, Lucile Saulnier, Lélio Renard Lavaud,        Yepeng Liu and Yuheng Bu. 2024. Adaptive text water-
  Marie-Anne Lachaux, Pierre Stock, Teven Le Scao,             mark for large language models.
  Thibaut Lavril, Thomas Wang, Timothée Lacroix,
  and William El Sayed. 2023. Mistral 7b.                    Yijian Lu, Aiwei Liu, Dianzhi Yu, Jingjing Li, and Irwin
                                                                King. 2024. An entropy-based text watermarking
Nikola Jovanović, Robin Staab, and Martin Vechev.              detection method.
  2024. Watermark stealing in large language mod-
  els. ArXiv preprint, abs/2402.19361.                       Colin Raffel, Noam Shazeer, Adam Roberts, Katherine
                                                               Lee, Sharan Narang, Michael Matena, Yanqi Zhou,
John Kirchenbauer, Jonas Geiping, Yuxin Wen,                   Wei Li, and Peter J. Liu. 2020. Exploring the limits
  Jonathan Katz, Ian Miers, and Tom Goldstein. 2023a.          of transfer learning with a unified text-to-text trans-
  A watermark for large language models. In Interna-           former. J. Mach. Learn. Res., 21:140:1–140:67.
  tional Conference on Machine Learning, ICML 2023,
  23-29 July 2023, Honolulu, Hawaii, USA, volume             Vinu Sankar Sadasivan, Aounon Kumar, Sriram Bala-
  202 of Proceedings of Machine Learning Research,             subramanian, Wenxiao Wang, and Soheil Feizi. 2024.
  pages 17061–17084. PMLR.                                     Can ai-generated text be reliably detected? Preprint,
                                                               arXiv:2303.11156.
John Kirchenbauer, Jonas Geiping, Yuxin Wen, Manli
  Shu, Khalid Saifullah, Kezhi Kong, Kasun Fer-              Hugo Touvron, Louis Martin, Kevin Stone, Peter Al-
  nando, Aniruddha Saha, Micah Goldblum, and Tom               bert, Amjad Almahairi, Yasmine Babaei, Nikolay
  Goldstein. 2023b. On the reliability of water-               Bashlykov, Soumya Batra, Prajjwal Bhargava, Shruti
  marks for large language models. ArXiv preprint,             Bhosale, Dan Bikel, Lukas Blecher, Cristian Canton
  abs/2306.04634.                                              Ferrer, Moya Chen, Guillem Cucurull, David Esiobu,
                                                               Jude Fernandes, Jeremy Fu, Wenyin Fu, Brian Fuller,
Kalpesh Krishna, Yixiao Song, Marzena Karpinska,               Cynthia Gao, Vedanuj Goswami, Naman Goyal, An-
  John Wieting, and Mohit Iyyer. 2023. Paraphras-              thony Hartshorn, Saghar Hosseini, Rui Hou, Hakan
  ing evades detectors of ai-generated text, but retrieval     Inan, Marcin Kardas, Viktor Kerkez, Madian Khabsa,
  is an effective defense. In Advances in Neural In-           Isabel Kloumann, Artem Korenev, Punit Singh Koura,
  formation Processing Systems 36: Annual Confer-              Marie-Anne Lachaux, Thibaut Lavril, Jenya Lee, Di-
  ence on Neural Information Processing Systems 2023,          ana Liskovich, Yinghai Lu, Yuning Mao, Xavier Mar-
  NeurIPS 2023, New Orleans, LA, USA, December 10              tinet, Todor Mihaylov, Pushkar Mishra, Igor Moly-
 - 16, 2023.                                                   bog, Yixin Nie, Andrew Poulton, Jeremy Reizen-
                                                               stein, Rashi Rungta, Kalyan Saladi, Alan Schelten,
Wojciech Kryscinski, Nazneen Rajani, Divyansh Agar-            Ruan Silva, Eric Michael Smith, Ranjan Subrama-
 wal, Caiming Xiong, and Dragomir Radev. 2022.                 nian, Xiaoqing Ellen Tan, Binh Tang, Ross Tay-
 BOOKSUM: A collection of datasets for long-form               lor, Adina Williams, Jian Xiang Kuan, Puxin Xu,
  Zheng Yan, Iliyan Zarov, Yuchen Zhang, Angela Fan,
  Melanie Kambadur, Sharan Narang, Aurelien Ro-
  driguez, Robert Stojnic, Sergey Edunov, and Thomas
  Scialom. 2023. Llama 2: Open foundation and fine-
  tuned chat models. Preprint, arXiv:2307.09288.
John Wieting, Kevin Gimpel, Graham Neubig, and Tay-
  lor Berg-kirkpatrick. 2022. Paraphrastic representa-
  tions at scale. In Proceedings of the 2022 Conference
  on Empirical Methods in Natural Language Process-
  ing: System Demonstrations, pages 379–388, Abu
  Dhabi, UAE. Association for Computational Linguis-
  tics.
Sam Witteveen and Martin Andrews. 2019. Paraphras-
  ing with large language models. In Proceedings of
  the 3rd Workshop on Neural Generation and Trans-
  lation, pages 215–220, Hong Kong. Association for
  Computational Linguistics.

Xuandong Zhao, Prabhanjan Ananth, Lei Li, and Yu-
  Xiang Wang. 2023. Provable robust watermarking
  for ai-generated text. Preprint, arXiv:2306.17439.
A     Additional Experiment Details

A.1    Algorithm for estimating the green list
To estimate the green list, we compare the distribu-
tion of tokens between watermarked text and text
from OpenWebText (Gokaslan et al., 2019) dataset
(to simulate the distribution of non-watermarked
text). We query the LLaMA-7B watermark model
with 50 token prompts from (Gokaslan et al., 2019)
to generate 256 token completions. We calculate
the relative token frequencies for the watermarked
text and text from the OpenWebText dataset. We
use a minor modification of the algorithm used in
(Zhao et al., 2023), with the difference being using     Figure 3: Comparision between the traditional F1 score
relative frequencies instead of absolute and using a     and generated-based F1 score. We can observe that
small positive threshold τ . We use a constant τ of      across all choices of γ, the traditional F1 metric can
1 × 10−6 across all our experiments.                     understate the security robustness.
   Dwtm and Dhuman refer to the distribution of to-
kens in watermarked and non-watermarked text.            B.1   Results for other choices of γ
Algorithm 1 Estimating the Green List tokens             We compare the F1 and generation-based F1 score
                                                         across other choices of γ (Figure 3). We consis-
 1: for every token v in the vocabulary V do
                                                         tently observe a gap between the two metrics. We
 2:    ∆(v) ← Dwtm (v) − Dhuman (v)
                                                         also note that we can reverse engineer the water-
 3:    if ∆(v) ≥ τ then
                                                         mark across all choices of γ. Additionally, we
 4:        v is in the Green List.
                                                         present the impact of paraphrasing on the water-
 5:    else
                                                         marking scheme in Table 6. Our results indicate
 6:        v is in the Red List.
                                                         that our attack remains highly effective regardless
 7:    end if
                                                         of the value of γ.
 8: end for
                                                         B.2   Results on Additional Models
                                                         We present the performance of watermarking
A.2 Estimating the green list using a different          schemes against paraphrasing attacks, using Pythia-
    base distribution                                    1.4b (Biderman et al., 2023) and Mistral 7B (Jiang
To evaluate the robustness of Algorithm 1, we            et al., 2023) as the base language models in Table 7
present additional results on estimating the green       and Table 8. For all experiments, we set the water-
list using the RealNewsLike subset of the c4 dataset     mark hyperparameters to γ = 0.5 and δ = 2.0. Our
(Raffel et al., 2020) as the base distribution (Dhuman   results demonstrate that the proposed paraphrasing
in Algorithm 1). The results of these experiments,       attack significantly degrades the performance of
summarized in Table 2, span evaluations on two           both watermarking schemes evaluated. These re-
distinct base models. Our findings demonstrate           sults indicate that our findings are applicable across
that the algorithm’s performance remains consis-         different model classes and sizes.
tent across different choices of base distribution,
                                                         B.3   Efficacy of our paraphrasing attack on
thus confirming its robustness.
                                                               prompts from diverse datasets
B     Additional Results                                 To demonstrate the effectiveness of our proposed
                                                         paraphrasing attack on generations from diverse
We present additional results for other choices of       domains, we evaluate our attack on prompts from
γ (0.1, 0.25) in §B.1 and present results on Pythia      arXiv papers (Cohan et al., 2018) and Booksum
1.4B and Mistral 7B in §B.2. These additional            (Kryscinski et al., 2022). We follow a similar setup
analyses serve to underscore the generalizability of     as explained in §4.1. These results also serve as
our findings.                                            evidence that the green list estimated once using a
                                             LLaMA 7B                                  Mistral 7B
                                 Precision    Recall     FPR       F1     Precision     Recall    FPR      F1
                UW                 0.89        0.46      0.05     0.61      0.91         0.51     0.05    0.65
               UW
                                   0.96        0.88      0.08     0.92      0.98         0.92     0.05    0.95
         generation-based
               SIR
                                   0.82        0.77      0.27     0.79      0.88         0.72     0.22    0.79
         generation-based

Table 2: We evaluate the performance of our watermark reverse engineering approach using a corpus of 1 million
tokens, with the RealNewsLike subset of the C4 dataset serving as the base distribution. Our assessment metrics
include precision, recall, false positive rate (FPR), and F1 score. These results indicate that our proposed paraphrasing
attack is robust to the choice of the base distribution we use to reverse engineer the watermark scheme.


                       Precision Recall FPR F1                                     TPR @ TPR @
                                                                 Attack                           P-SP PPL
                                                                                   1% FPR 10% FPR
          UW              0.89      0.48 0.05 0.62
                                                                 No Attack    100.0              100.0      1.0 15.3
          UW
                          0.96      0.92 0.09 0.93               DIPPER (L20) 99.2               99.8      0.95 11.8
    generation-based
                                                                 DIPPER (L60) 93.2               98.0      0.90 11.0
          SIR
                          0.88      0.80 0.24 0.83               Ours (L20)           9.0 ↓      19.2 ↓    0.88 12.3
    generation-based
                                                                 Ours (L60)           0.2 ↓       0.6 ↓    0.81 11.9
Table 3: We report the precision, recall, FPR and F1 for
reverse engineering the watermarking using 1 million            Table 4: Paraphrasing attacks against EWD algorithm.
tokens. This table complements the results reported in
Figure 1 and provides additional insight that the differ-                          TPR @ TPR @
ence in F1 score is primarily driven by the difference           Attack                           P-SP PPL
                                                                                   1% FPR 10% FPR
in recall. This aligns with our intuition that we fail to
correctly classify tokens that are less frequent.                No Attack            96.5       99.7       1.0 11.6
                                                                 DIPPER (L20)         67.2       91.7      0.94 7.9
                                                                 DIPPER (L60)         43.5       82.0      0.90 7.8
particular dataset (OpenWebText (Gokaslan et al.,
                                                                 Ours (L20)         57.2 ↓       89.5 ↓    0.92 8.4
2019) in this case) can be used to launch paraphras-
                                                                 Ours (L60)         33.7 ↓       76.0 ↓    0.88 8.4
ing attacks on a variety of downstream datasets.
The results are summarized in Table 9 and Table 10              Table 5: Paraphrasing attacks against Adaptive Text
for arXiv papers and Booksum dataset respectively.              Watermark.

C     Paraphrasing attacks against EWD
                                                                the effectiveness of the paraphrasing attack.
Entropy-based Text Watermarking Detection
(EWD) (Lu et al., 2024) introduces a novel ap-
proach to watermark detection by incorporating
token entropy. This method assigns higher impor-
tance to high-entropy tokens during the detection
process, thereby enhancing detection performance
in low-entropy contexts. We conducted an em-
pirical investigation into the robustness of EWD
against paraphrasing attacks. The results of our
analysis are presented in Table 4, providing insights
into the method’s resilience to paraphrasing attacks.
From the results we can observe that incorporating
the estimated green list can significantly improve
                        UNIGRAM-WATERMARK with γ = 0.1            UNIGRAM-WATERMARK with γ = 0.25
                       TPR @         TPR @                        TPR @        TPR @
      Attack                                    P-SP     PPL                               P-SP     PPL
                       1% FPR       10% FPR                       1% FPR      10% FPR
      No Attack          97.0         99.8       1.00    13.03      99.0        100.0       1.0    15.27
      DIPPER-L20         76.6         94.8       0.94    10.33      87.2        98.6       0.95    12.33
      DIPPER-L60         49.2         83.6       0.90     9.85      65.2        89.8       0.90    11.05
      Ours-L20           14.0         45.6       0.90    10.68      10.6         31.6      0.87     12.2
      Ours-L60            2.8         15.8       0.85    10.20      1.6           7.6      0.81     11.4

Table 6: Performance of UNIGRAM-WATERMARK (Zhao et al., 2023) across different fractions of green list γ. We can
observe that our attack is highly effective irrespective of the value of γ.


                                  UNIGRAM-WATERMARK                                SIR
                        TPR @         TPR @                       TPR @        TPR @
       Attack                                     P-SP    PPL                              P-SP    PPL
                        1% FPR       10% FPR                      1% FPR      10% FPR
       No Attack          99.4        100.0        1.0    18.7     100.0        100.0       1.0    21.1
       DIPPER-L20         96.2        99.0        94.6    13.7     87.5         98.4       0.95    15.3
       DIPPER-L60         81.8        97.0        90.7    12.1     69.3         93.3       0.91    13.2
       Ours -L20           4.2         13.6       0.88    14.4      11.1         43.1      0.90    15.6
       Ours -L60           1.6          2.8       0.79    12.9       4.2         14.2      0.85    13.6

Table 7: Performance of UNIGRAM-WATERMARK and SIR against paraphrasing attacks. Pythia-1.4B is used as the base
language model for all the experiments.


                                  UNIGRAM-WATERMARK                                SIR
                        TPR @         TPR @                       TPR @        TPR @
       Attack                                     P-SP    PPL                              P-SP    PPL
                        1% FPR       10% FPR                      1% FPR      10% FPR
       No Attack          98.4         99.8        1.0    15.8      83.3         93.5       1.0    11.9
       DIPPER-L20         87.4         98.0       0.95    11.8      48.0         72.2      0.95    9.6
       DIPPER-L60         64.6         91.4       0.91    10.7      25.5         52.8      0.92    9.2
       Ours -L20           5.4         30.9       0.89    12.5       1.3         6.6        0.9    10.4
       Ours -L60           0.4          4.0       0.82    11.7       0.2         1.1       0.82    10.4

Table 8: Performance of UNIGRAM-WATERMARK and SIR against paraphrasing attacks. Mistral 7B is used as the base
language model for all the experiments.


                                  UNIGRAM-WATERMARK                                 SIR
                        TPR @        TPR @                         TPR @        TPR @
     Attack                                      P-SP     PPL                               P-SP     PPL
                        1% FPR      10% FPR                        1% FPR      10% FPR
     No Attack            100          100          1      27.9      98.6        100.0       1.0     29.6
     DIPPER (L20)         93.4         99.2       0.93    19.87      65.3        87.7       0.94     22.0
     DIPPER (L60)         57.2         88.8       0.88     16.3      23.1        59.3       0.88    16.80
     Ours (L20)           2.4 ↓       11.2 ↓      0.85    19.1      2.6 ↓       11.7 ↓      0.86    17.87

  Table 9: Result demonstraing the efficacy of paraphrasing attacks on prompts from the arXiv papers dataset.
                              UNIGRAM-WATERMARK                                SIR
                    TPR @        TPR @                         TPR @       TPR @
  Attack                                     P-SP     PPL                               P-SP    PPL
                    1% FPR      10% FPR                        1% FPR     10% FPR
  No Attack            99.8       100.0        1.0    28.1       99.3        99.7        1.0    25.0
  DIPPER (L20)         99.6       100.0       0.94    24.4       91.7         74        0.94    23.8
  DIPPER (L60)         92.0        98.4       0.87    22.5       39.1        68.2       0.88    20.6
  Ours (L20)          9.8 ↓       26.4 ↓      0.83    24.61     16.8 ↓      32.4 ↓      0.87    22.9

Table 10: Result demonstraing the efficacy of paraphrasing attacks on prompts from the Booksum dataset.
