                                                                     A Watermark for Large Language Models


                                                  John Kirchenbauer * Jonas Geiping * Yuxin Wen Jonathan Katz Ian Miers Tom Goldstein
                                                                                         University of Maryland


                                                                 Abstract




arXiv:2301.10226v4 [cs.LG] 1 May 2024
                                        Potential harms of large language models can be mitigated                            Prompt



                                                                                                                                                           Num tokens
                                        by watermarking model output, i.e., embedding signals into       …The watermark detection algorithm


                                                                                                                                                                        Z-score   p-value
                                                                                                         can be made public, enabling third
                                        generated text that are invisible to humans but algorithmi-      parties (e.g., social media
                                        cally detectable from a short span of tokens. We propose a       platforms) to run it themselves, or
                                                                                                         it can be kept private and run behind
                                        watermarking framework for proprietary language models.          an API. We seek a watermark with the
                                        The watermark can be embedded with negligible impact             following properties:
                                        on text quality, and can be detected using an efficient open-                    No watermark
                                                                                                        Extremely efficient on average term
                                        source algorithm without access to the language model API       lengths and word frequencies on
                                        or parameters. The watermark works by selecting a random-       synthetic, microamount text (as little
                                        ized set of “green” tokens before a word is generated, and      as 25 words)                           56 .31                             .38
                                                                                                        Very small and low-resource key/hash
                                        then softly promoting use of green tokens during sampling.      (e.g., 140 bits per key is sufficient
                                        We propose a statistical test for detecting the watermark       for 99.999999999% of the Synthetic
                                        with interpretable p-values, and derive an information-         Internet
                                        theoretic framework for analyzing the sensitivity of the                       With watermark
                                                                                                        - minimal marginal probability for a
                                        watermark. We test the watermark using a multi-billion          detection attempt.
                                        parameter model from the Open Pretrained Transformer            - Good speech frequency and energy                 36 7.4 6e-14
                                        (OPT) family, and discuss robustness and security.              rate reduction.
                                                                                                        - messages indiscernible to humans.
                                                                                                        - easy for humans to verify.
                                        1. Introduction
                                                                                                        Figure 1. Outputs of a language model, both with and without
                                        Large language models (LLMs), such as the recently de-          the application of a watermark. The watermarked text, if written
                                        veloped ChatGPT, can write documents, create executable         by a human, is expected to contain 9 “green” tokens, yet it con-
                                        code, and answer questions, often with human-like capa-         tains 28. The probability of this happening by random chance is
                                        bilities (Schulman et al., 2022). As these systems become       ≈ 6×10−14 , leaving us extremely certain that this text is machine
                                        more pervasive, there is increasing risk that they may be       generated. Words are marked with their respective colors. The
                                        used for malicious purposes (Bergman et al., 2022; Mirsky       model is OPT-6.7B using multinomial sampling. Watermark
                                        et al., 2023). These include social engineering and election    parameters are γ, δ = (0.25, 2). The prompt is the whole para-
                                        manipulation campaigns that exploit automated bots on so-       graph marked in blue below.
                                        cial media platforms, creation of fake news and web content,
                                        and use of AI systems for cheating on academic writing and
                                                                                                          In this work, we study watermarking of language
                                        coding assignments. Furthermore, the proliferation of syn-
                                                                                                          model output. A watermark is a hidden pattern in
                                        thetic data on the web complicates future dataset creation
                                                                                                          text that is imperceptible to humans, while making
                                        efforts, as synthetic data is often inferior to human content
                                                                                                          the text algorithmically identifiable as synthetic. We
                                        and must be detected and excluded before model training
                                                                                                          propose an efficient watermark that makes synthetic
                                        (Radford et al., 2022). For many reasons, the ability to de-
                                                                                                          text detectable from short spans of tokens (as few as
                                        tect and audit the usage of machine-generated text becomes
                                                                                                          25 tokens), while false-positives (where human text
                                        a key principle of harm reduction for large language mod-
                                                                                                          is marked as machine-generated) are statistically im-
                                        els (Bender et al., 2021; Crothers et al., 2022; Grinbaum &
                                                                                                          probable. The watermark detection algorithm can be
                                        Adomaitis, 2022).
                                                                                                          made public, enabling third parties (e.g., social media
                                          *
                                            Equal contribution . Code and demo are available at           platforms) to run it themselves, or it can be kept private
                                        github.com/jwkirchenbauer/lm-watermarking.                        and run behind an API. We seek a watermark with the
                                        Correspondence to: John Kirchenbauer <jkirchen@umd.edu>.          following properties:
                                    A Watermark for Large Language Models. Page 2 of 13.

   • The watermark can be algorithmically detected with-           quences have low entropy; the first few tokens strongly
     out any knowledge of the model parameters or access           determine the following tokens.
     to the language model API. This property allows the
                                                                   Low entropy text creates two problems for watermarking.
     detection algorithm to be open sourced even when the
                                                                   First, both humans and machines provide similar if not
     model is not. This also makes detection cheap and fast
                                                                   identical completions for low entropy prompts, making it
     because the LLM does not need to be loaded or run.
                                                                   impossible to discern between them. Second, it is difficult
   • Watermarked text can be generated using a standard            to watermark low entropy text, as any changes to the choice
     language model without re-training.                           of tokens may result in high perplexity, unexpected tokens
                                                                   that degrade the quality of the text. Later, we rigorously de-
   • The watermark is detectable from only a contiguous            fine sentence entropy, and analyze its impact on watermark
     portion of the generated text. This way, the watermark        detection.
     remains detectable when only a slice of the generation
     is used to create a larger document.
                                                                   2. A simple proof of concept
   • The watermark cannot be removed without modifying
                                                                   We start out by describing a simple “hard” red list watermark
     a significant fraction of the generated tokens.
                                                                   in Algorithm 1 that is easy to analyze, easy to detect and
   • We can compute a rigorous statistical measure of con-         hard to remove. The simplicity of this approach comes at the
     fidence that the watermark has been detected.                 cost of poor generation quality on low entropy sequences.
                                                                   We will discuss more sophisticated strategies later.
1.1. Notation & Language model basics
                                                                   Algorithm 1 Text Generation with Hard Red List
Language models have a “vocabulary” V containing words
                                                                     Input: prompt, s(−Np ) · · · s(−1)
or word fragments known as “tokens.” Typical vocab-
                                                                     for t = 0, 1, · · · do
ularies contain |V| = 50, 000 tokens or more (Radford
                                                                       1.   Apply the language model to prior tokens
et al., 2019; Liu et al., 2019). Consider a sequence of
                                                                            s(−Np ) · · · s(t−1) to get a probability vector p(t)
T tokens {s(t) } ∈ V T . Entries with negative indices,
                                                                            over the vocabulary.
s(−Np ) , · · · , s(−1) , represent a “prompt” of length Np and
s(0) , · · · , s(T ) are tokens generated by an AI system in re-       2.    Compute a hash of token s(t−1) , and use it to
sponse to the prompt.                                                        seed a random number generator.
A language model (LM) for next word prediction is a func-              3.    Using this seed, randomly partition the vocab-
tion f , often parameterized by a neural network, that accepts               ulary into a “green list” G and a “red list” R of
as input a sequence of known tokens s(−Np ) , · · · , s(t−1) ,               equal size.
which contains a prompt and the first t − 1 tokens already
produced by the language model, and then outputs a vector              4.   Sample s(t) from G , never generating any token
of |V | logits, one for each word in the vocabulary. These                  in the red list.
logits are then passed through a softmax operator to convert         end for
them into a discrete probability distribution over the vocab-
ulary. The next token at position t is then sampled from this      The method works by generating a pseudo-random red list
distribution using either standard multinomial sampling, or        of tokens that are barred from appearing as s(t) . The red list
greedy sampling (greedy decoding) of the single most likely        generator is seeded with the prior token s(t−1) , enabling the
next token. Additionally, a procedure such as beam search          red list to be reproduced later without access to the entire
can be employed to consider multiple possible sequences            generated sequence.
before selecting the one with the overall highest score.
                                                                   Detecting the watermark. While producing watermarked
1.2. A caveat: The difficulty of watermarking                      text requires access to the language model, detecting the
     low-entropy sequences                                         watermark does not. A third party with knowledge of the
                                                                   hash function and random number generator can re-produce
Consider the following two sequences of tokens, with               the red list for each token and count how many times the red
prompts in red:                                                    list rule is violated. We can detect the watermark by testing
The quick brown fox jumps over the lazy dog                        the following null hypothesis,
     for(i=0;i<n;i++) sum+=array[i]
                                                                            H0 : The text sequence is generated with
Were they produced by a human or by a language model?                                                                          (1)
Determining this is fundamentally hard because these se-                            no knowledge of the red list rule.
                                     A Watermark for Large Language Models. Page 3 of 13.

Because the red list is chosen at random, a natural writer is       the language model from producing them. For example,
expected to violate the red list rule with half of their tokens,    the token “Barack” is almost deterministically followed
while the watermarked model produces no violations. The             by “Obama” in many text datasets, yet “Obama” may be
probability that a natural source produces T tokens without         disallowed by the red list.
violating the red list rule is only 1/2T , which is vanishingly
                                                                    A better behavior is to use a “soft” watermarking rule that
small even for short text fragments with a dozen words. This
                                                                    is only active for high-entropy text that can be impercep-
enables detection of the watermark (rejection of H0 ) for,
                                                                    tibly watermarked. As long as low-entropy sequences are
e.g., a synthetic tweet.
                                                                    wrapped inside a passage with enough total entropy, the
A more robust detection approach uses a one proportion              passage will still easily trigger a watermark detector, solv-
z-test to evaluate the null hypothesis. If the null hypothesis      ing the problem described in Section 1.2. Further, one can
is true, then the number of green list tokens, denoted |s|G ,       combine the watermark with a beam search decoder that
has expected value T /2 and variance T /4. The z-statistic          “irons-in” the watermark. By searching the hypothesis space
for this test is                                                    of likely token sequences, candidates sequences with a high
                                        √                           density of tokens in the green list are found, resulting in a
                  z = 2(|s|G − T /2)/ T .                  (2)      high strength watermark with minimal perplexity cost.
We reject the null hypothesis and detect the watermark if z
is above a chosen threshold. Suppose we choose to reject            3. A more sophisticated watermark
the null hypothesis if z > 4. In this case, the probability of
a false positive is 3 × 10−5 , which is the one-sided p-value       We now discuss the “soft” watermark that promotes the
corresponding to z > 4. At the same time, we will detect            use of the green list for high entropy tokens when many
any watermarked sequence with 16 or more tokens (the                good choices are available, while having little impact on the
minimum value of T that produces z = 4 when |s|G =T).               choice of low-entropy tokens that are nearly deterministic.

How hard is it to remove the watermark? The use of                  To derive this watermark, we examine what happens in the
the one proportion z-test makes removal of the watermark            language model just before it produces a probability vector.
difficult. Consider the case of a watermarked sequence              The last layer of the language model outputs a vector of
of length T = 1000. Suppose an adversary modifies 200               logits l(t) . These logits get converted into a probability
tokens in the sequence to add red list words and scrub the          vector p(t) using the softmax operator
watermark. A modified token at position t can violate the                           (t)        (t)
                                                                                   pk = exp(lk )/
                                                                                                    X        (t)
                                                                                                        exp(li ).
red list rule at position t. Furthermore, the value of st                                              i
determines the red list for token st+1 , and a maximally
adversarial choice of st will put st+1 in violation of the red      Rather than strictly prohibiting the red list tokens, Algorithm
list rule as well. For this reason, 200 token flips can create      2 adds a constant δ to the logits of the green list tokens.
at most 400 violations of the red list rule. Unfortunately          The soft red list rule adaptively enforces the watermark in
for the attacker, this maximally adversarial sequence with          situations where doing so will have little impact on quality,
600 remaining green √ list tokens still produces a z-statistic of   while almost ignoring the watermark rule in the low entropy
2(600 − 1000/2)/ 1000 ≈ 6.3, and a p-value of ≈ 10−10 ,             case where there is a clear and unique choice of the “best”
leaving the watermark readily detectable with extremely                                                (t)
                                                                    word. A highly likely word with pk ≈ 1 has a much larger
high confidence. In general, removing the watermark of a            logit than other candidates, and this will remain the largest
long sequence requires modifying roughly one quarter of             regardless of whether it is in the red list. But when the
the tokens or more.                                                 entropy is high, there are many comparably large logits
Note the analysis above assumes the attacker has complete           to choose from, and the δ rule has a large impact on the
knowledge of the watermark, and each selected token is              sampling distribution, strongly biasing the output towards
maximally adversarial (which likely has a negative impact           the green list.
on quality). Without knowledge of the watermark algorithm,
each flipped token has only a 50% chance of being in the            3.1. Detecting the soft watermark
red list, as does the adjacent token. In this case, the attacker
                                                                    The process for detecting the soft watermark is identical to
above only creates 200 red list words (in expectation) by
                                                                    that for the hard watermark. We assume the null hypothesis
modifying 200 tokens. Methods for keeping the watermark
                                                                    (1) and compute a z-statistic using Equation (2). We reject
algorithm secret but available via API are discussed in
                                                                    the null hypothesis and detect the watermark if z is greater
Section 5.
                                                                    than a threshold. For arbitrary γ we have
Drawbacks of the hard red list rule. The hard red list rule                                          p
handles low entropy sequences in a simple way; it prevents                        z = (|s|G − γT )/ T γ(1 − γ).              (3)
                                        A Watermark for Large Language Models. Page 4 of 13.

Algorithm 2 Text Generation with Soft Red List                       consider two more sampling schemes, greedy decoding and
  Input: prompt, s(−Np ) · · · s(−1)                                 beam search.
         green list size, γ ∈ (0, 1)                                 We need a definition of entropy that is appropriate for our
         hardness parameter, δ > 0                                   analysis. The strength of our watermark is weak when the
  for t = 0, 1, · · · do                                             distribution over tokens has a large “spike” concentrated
    1.   Apply the language model to prior tokens                    on one or several tokens. We define the following type of
         s(−Np ) · · · s(t−1) to get a logit vector l(t) over        entropy to quantify this phenomenon.
         the vocabulary.
                                                                     Definition 4.1. Given a discrete probability vector p and a
    2.      Compute a hash of token s(t−1) , and use it to           scalar z, we define the spike entropy of p with modulus z as
            seed a random number generator.                                                        X      pk
                                                                                       S(p, z) =               .
    3.      Using this random number generator, randomly                                               1 + zpk
                                                                                                   k
            partition the vocabulary into a “green list” G of
            size γ|V |, and a “red list” R of size (1 − γ)|V |.
                                                                     Like the classical Shannon entropy, the spike entropy is
    4.       Add δ to each green list logit. Apply the soft-         a measure of how spread out a distribution is; The spike
                                                                                                               1
             max operator to these modified logits to get a          entropy assumes its minimal value of 1+z      when the en-
             probability distribution over the vocabulary.           tire mass of p is concentrated at a single location, and its
                                                                     maximal value of NN+z when the mass of p is uniformly
                                      (t)                                                                    pk
                               exp(lk +δ)
                                                          , k∈G      distributed. For large z, the value of 1+zp k
                                                                                                                   ≈ 1/z when
                                (t)                 (t)
                 P                   P
           (t)            exp(l     )+     i∈G exp(li +δ)            pk > 1/z and ≈ 0 for pk < 1/z. For this reason, one can
         p̂k =        i∈R      i
                                         (t)
                                  exp(lk )
                 
                 P             (t)   P             (t)   , k ∈ R.   interpret the spike entropy as a softened measure of the
                      i∈R exp(li   )+   i∈G exp(li   +δ)
                                                                     number of entries in p greater than 1/z.

    5.   Sample the next token, s(t) , using the water-              The following theorem predicts the number of green list
         marked distribution p̂(t) .                                 tokens that appear in a sequence with the watermark.
  end for                                                            Theorem 4.2. Consider watermarked text sequences of T
                                                                     tokens. Each sequence is produced by sequentially sam-
                                                                     pling a raw probability vector p(t) from the language model,
Consider again the case in which we detect the watermark             sampling a random green list of size γN , and boosting the
for z > 4. Just like in the case of the hard watermark, we           green list logits by δ using Equation 4 before sampling each
get false positives with rate 3 × 10−5 . In the case of the          token. Define α = exp(δ), and let |s|G denote the number
hard watermark, we could detect any watermarked sequence             of green list tokens in sequence s.
of length 16 tokens or more, regardless of the properties            If a randomly generated watermarked sequence has average
of the text. However, in the case of the soft watermark our          spike entropy at least S ⋆ , i.e.,
ability to detect synthetic text depends on the entropy of                                                    
the sequence. High entropy sequences are detected with                         1X          (t) (1 − γ)(α − 1)
                                                                                     S p ,                       ≥ S⋆,
relatively few tokens, while low entropy sequences require                     T t                1 + (α − 1)γ
more tokens for detection. Below, we rigorously analyze
the detection sensitivity of the soft watermark, and its             then the number of green list tokens in the sequence has
dependence on entropy.                                               expected value at least

                                                                                                    γαT
4. Analysis of the soft watermark                                                    E |s|G ≥                S⋆,
                                                                                                1 + (α − 1)γ
In this section, we examine the expected number of green list
tokens used by a watermarked language model and analyze              Furthermore, the number of green list tokens has variance
the dependence of this quantity on the entropy of a generated        at most
text fragment. Our analysis assumes the red list is sampled                              γαS ⋆
                                                                                                   
                                                                                                              γαS ⋆
                                                                                                                        
uniformly at random. This is a deviation from the method                 Var |s|G ≤ T               1−                    .
                                                                                      1 + (α − 1)γ        1 + (α − 1)γ
used in practice, which generates red lists using a pseudo-
random number generator seeded with previous tokens. The             If we have chosen γ ≥ .5, then we can use the strictly looser
consequences of pseudo-random sampling are explored in               but simpler bound
Section 5. We analyze the case in which text is generated
by multinomial random sampling. In our experiments, we                                 Var |s|G ≤ T γ(1 − γ).
                                   A Watermark for Large Language Models. Page 5 of 13.

Remark. It may seem like there are a lot of messy constants     involve data memorization; the model regurgitates a copy
floating around in this bound. However, when we choose          (or near copy) of human-written text which is therefore not
γ = 12 and δ = ln(2) ≈ 0.7, this bound simplifies to            detectable as machine-written. A detailed exploration of
                                                              model accuracy is presented in Section 6, with more genera-
              2     ⋆              2     ⋆      2 ⋆             tion examples provided in Appendix A.1.
     E |s|G ≥ T S , Var |s|G ≤ T S 1 − S
              3                    3            3
                                                                Evaluating Repetitive Text. A subtlety of the proposed
        ⋆                                                       approach is that tokens in the green list are only pseudo-
where S is a bound on spike entropy with modulus 1/3. If
we study the “hard” red list rules by choosing γ = 21 and       random, and n-grams of text that are repeated will always
letting δ → ∞, we have                                          be scored in the same manner. Assume a 2-gram, such as
                                                                “Barack Obama” happens to green-list “Obama”. Repetitive
        E |s|G ≥ T S ⋆ , Var |s|G ≤ T S ⋆ (1 − S ⋆ )            usage of this 2-gram would result in a higher than expected
                                                                number of green tokens. In a worst-case scenario, human-
where S ⋆ is a bound on spike entropy with modulus 1.           generated text with a high number of repetitions of this
                                                                2-gram may be erroneously flagged as machine-generated.
4.1. Sensitivity of the watermark test
                                                                Two remedies are possible: The first is to simply increase
The sensitivity of the soft watermark can be computed using     the length h of the PRNG function, thereby increasing the
standard type-II error analysis. For illustrative purposes,     variability of the green-listed words, as larger (h + 1)-grams
we estimate the type-II (false negative) error rate of a soft   are much less likely to be repeated. A better remedy
watermark with γ = .5 and δ = 2. We assume 200 tokens           (possibly used in conjunction with the first) is not to count
are generated using OPT-1.3B (Zhang et al., 2022) using         repeated n-grams when checking for the watermark. In
prompts from the C4 dataset’s RealNewsLike subset (Raffel       the example above, the 2-gram “Barack Obama” would
et al., 2019). We also assume a detection threshold of z = 4    be counted on its first occurrence, and then subsequently
(which occurs at ∼ 128.2/100 tokens) which gives us a           ignored when it appears again; it is counted as neither green
type-I error (false positive) rate of 3 × 10−5 .                nor red, and the token counter T is not incremented.
Theoretical bound. Our generations have an average spike        In addition to preventing false positives, skipping repeated
entropy per sample of S = 0.807 over ∼ 500 generations.         n-grams can also make the detector more sensitive. A re-
Theorem 4.2 says that the expected number of green list         peated n-gram is likely to be low-entropy, and so it will not
tokens per generation is at least 142.2. Indeed, the empiri-    contribute to the strength of the watermark. By excluding
cal average is 159.5. For sequences with entropy equal to       these from the count, we keep the green list fraction high
the mean (S = 0.807) we get σ ≤ 6.41 tokens, and 98.6%          and maintain high sensitivity.
sensitivity (1.4% type-II error rate), using a standard Gaus-
sian approximation for the green list count. Note, this is a    4.2. Impact on quality of generated text
lower bound on the sensitivity for this particular entropy.
If we use the true empirical mean of 159.5 rather than the      A soft watermark has very little impact on the perplexity of
theoretical bound, we get a 5.3 × 10−7 type-II error rate, a    tokens with extremely high or low entropy. When the distri-
realistic approximation but not a rigorous lower bound.         bution produced by the language model is uniform (maximal
                                                                entropy), the randomness of the green list results in tokens
Empirical sensitivity. Empirically, 98.4% of generations        being uniformly sampled, and the perplexity remains un-
are detected at the z = 4 (128 token) threshold when multi-     touched. Conversely, in the case of minimal entropy, where
nomial sampling is used. When 4-way beam search over a          all probability mass is concentrated on a single token, the
greedy decoding is used, we get 99.6% empirical sensitivity.    soft watermark rule has no effect and there is once again no
Unlike the theoretical bounds, these are computed over all      impact on perplexity.
generations, which have the same length but vary in their
individual entropies. Here, the primary source of type-II       The watermark rule does impact perplexity for tokens of
errors is low entropy sequences, as calculations above show     moderate entropy. In this case, we can provide the following
that we expect a very low error rate when the entropy lies      simple bound that holds uniformly over all entropy values.
near the mean. To validate this, we examine the subset of
375/500 generations that have spike entropy above the 25th
                                                                Theorem 4.3. Consider a sequence s(i) , −Np < i < T.
percentile, of which we detect 100% of generations at the
                                                                Suppose the (non-watermarked) language model produces
z = 4 threshold.
                                                                a probability vector p(T ) for the token at position T. The
What do failure cases look like? We display typical suc-        watermarked model predicts the token at position T using
cess and failure cases for the watermark in Table 1. We         modified probability vector p̂(T ) . The expected perplexity of
observe that low-entropy (undetectable) sequences typically     the T th token with respect to the randomness of the red list
                                                     A Watermark for Large Language Models. Page 6 of 13.

 prompt                                  real completion                        no watermark (NW)                      watermarked (W)                       S      (W)     (NW)   (W)
                                                                                                                                                                    z       PPL    PPL

 ...tled out of court and publicly       returned with some moderate hits       continued to tour, and Barry became    ’ 1990 album, “Spirits of the         0.68   12.73   3.15   1.93
 reconciled.\nIn the ’80s the band’s     in the late 1990s and were inducted    a television producer.\nBut in the     Century,” was a mixed critical and
 popularity waned in the United          into the Rock and Roll Hall of         early ’90s, the Bee Gees’ popularity   commercial success.\nWhen the
 States but remained strong abroad.      Fame in 1997. With his brothers,       remained high. They scored a           brothers were nominated for a
 Robin released three solo albums,       Mr. Gibb won six Grammys.\nIn          hit with “Don’t Stop Believing”        Grammy Award in 1990, Mr. Gibb’s
 with limited success. The Bee Gees      addition to his wife and his brother   in 1990, and in 1992 the Bee           “You Should Be Dancing” and
                                         [...continues]                         Ge[...continues]                       “Massachusetts,[...continues]

 ... logged into their Google account    Analytics accounts for each indi-      Analytics data to calculate ranking    + accounts to see different num-      0.77   11.88   9.24   4.10
 and have verified profiles that match   vidual web site you manage. The        sentiment.\nGoogle have a new          bers.\nGoogle also released
 queries for the site.\nGoogle’s John    topic came up before, as long as       feature called Keyword Difficulty      their own great blog post on the
 Mueller said there is no ranking        you are not spamming Google -          Analysis that shows you the            news algorithm. They give lots
 benefit in using different Google       there also is no down side to using    keywords your competitors are          of great advice to help your site
 Search Console and Google               the same accounts across multiple      ranking for. It shows the demand       do better.\nFinally, at the end of
                                         we[...continues]                       curve as [...continues]                September [...continues]

 ...1 on the season with a 2.76 GAA      stopped 18 of 19 shots in the Blue     stopped 28 of 30 shots in the Blue     stopped 30 of 34 shots in the Blue    0.62   2.40    1.33   1.45
 and.906 save percentage.\nMar. 11       Jackets’ 2-0 loss to the Islanders     Jackets’ 3-2 shootout loss to the      Jackets’ 6-2 win over the Canadiens
 5:28 PM PT6:28 PM MT7:28 PM             on Monday. The defeat dropped          Islanders on Sunday. The loss          on Monday. The victory pushed
 CT8:28 PM ET0:28 GMT8:28 5:28           him to 29-22-1 on the season           dropped him to 30-22-1 on the          him to 31-21-1 on the season
 PM MST6:28 PM CST7:28 PM                with a 2.74 GAA and.907 save           season with a 2.76 GAA and.906         with a 2.72 GAA and.908 save
 EST4:28 UAE (+1)20:28 ET21:28           percentage.\nMar. 9 5:41 PM            save percentage.\nMar. 10 6:15 PM      percentage.\nMar. 10 11:49 AM
 BRT - Sergei Bobrovsky                  PT6:41 PM MT7:[...continues]           PT7:15[...continues]                   PT12:49 PM [...continues]

 ...cond season at Hall Bros             we copped a few floggings with         we copped a few floggings with         we copped a few floggings with        0.58   -1.13   1.05   1.04
 Oval.\nThe defender also ad-            all those juniors blokes coming        all those juniors blokes coming        all those juniors blokes coming
 mitted his surprise at Young’s run to   in,” Galvin said.\n“Now, we’ve         in,” Galvin said.\n“Now, we’ve         in,” Galvin said.\n“Now, we’ve
 the finals but credited the injection   kept that core group together          kept that core group together          kept that core group together
 of youth into the side.\n“We were       for two years and I think we’ve        for two years and I think we’ve        for two years and I think we’ve
 really in a building phase last year    come along quicker than we             come along quicker than we             come along quicker than we
 and                                     anticipated.\nROCK[...continues]       anticipated.\n“Tha[...continues]       anticipated.\n“Tha[...continues]



Table 1. Selected outputs from non-watermarked (NW) and watermarked (W) multinomial sampling using γ = 0.5 and δ = 2.0. The
examples in the first two rows have high entropy and correspondingly high z-scores, without any perceptible degradation in output
quality. The two lower rows are failure cases where the watermark is too weak to be detected – they have low entropy and correspond-
ing low z-scores. Anecdotally, failure cases typically seem to involve data memorization in which the model regurgitates a near-copy
of human text. Note the output similarity between the generated and “real” human text in the bottom two rows. Memorization leads
to large, high confidence logit values that constrain the outputs. Another common factor in failure cases is templated outputs (see the
date/time formatting in row 3) that constrain model choices.

partition is                                                                                       K; a private red list for token s(t) can then be generated in
                 X (T )   (T )
                                                                                                   a manner similar to what was described earlier, but now by
            E     p̂k ln(pk ) ≤ (1 + (α − 1)γ)P ∗ ,                                                first computing FK (s(t−h) , · · · , s(t−1) ), a pseudorandom
          G,R
                   k                                                                               function evaluated on the prior h tokens.
                               (T )  (T )
where P ∗ =
                        P
                            k pk ln(pk ) is the perplexity of the                                  An attacker can discover the watermarking rules by ob-
original model.                                                                                    serving occurrences of token tuples in generated text and
                                                                                                   tabulating the frequencies of the immediately subsequent
5. Private Watermarking                                                                            tokens, even if the underlying key is unknown. To tabulate
                                                                                                   every red list in such a brute-force attack, |V|1+h tokens
The watermark algorithms above are designed to be pub-                                             need to be submitted to the detection API. When h = 1,
lic. A watermark can also be operated in private mode, in                                          the red lists produced by many tokens could be discovered
which the algorithm uses a random key that is kept secret and                                      (at least partially) with conceivable effort. This brute-force
hosted behind a secure API. If the attacker has no knowledge                                       method is ineffective for h ≫ 1, as there is now a unique
of the key used to produce the red list, it becomes more diffi-                                    red list for each ordered combination of words. At the same
cult for the attacker to remove the watermark as the attacker                                      time, large values of h decrease watermark robustness when
does not know which tokens are in the red list. However,                                           a naive method is used. When, say, h = 5 consecutive
testing for the presence of the watermark now requires using                                       tokens are used to produce a red list, an adversarial change
the same secure API and, if this API is public, access needs                                       to just one of those tokens randomizes the red list for 5
to be monitored to prevent an adversary from making too                                            different downstream tokens, increasing the number of red
many queries using minor variants of the same sequence.                                            list words by 2.5 (in expectation) if γ = .5. We call this
                                                                                                   downstream impact attack amplification. To limit amplifica-
Let F be a pseudorandom function (PRF) that, for simplicity,
                                                                                                   tion, we suggest using a small window (h = 2 or 3) when
we view as accepting arbitrary length inputs and producing
                                                                                                   using the naive watermarking rule.
output as long as needed. F could be a standard block cipher
like AES or a cryptographic hash function like SHA3. To
create a private watermark, we first choose a random key
                                     A Watermark for Large Language Models. Page 7 of 13.

Algorithm 3 Robust Private Watermarking                              used as input to F . For simplicity, Algorithm 3 is presented
  Input: prompt s    (−Np )
                          ···s   (−1)                                as a greedy sampler, but can be easily extended to handle
         PRF F with key K                                            multinomial sampling or beam search.
         hardness parameter δ > 0                                    Boosting Watermark Privacy with Multiple Keys. A
         window width h > 0                                          straightforward add-on to significantly boost the difficulty
  for t = 0, 1, · · · do                                             of brute-forcing a hidden watermark scheme is to have k >
    1.   Apply the language model to s(−Np ) · · · s(t−1)            1 different hidden keys, and to randomly choose one for
         to get a logit vector l(t) over the vocabulary.             each generation. At detection time, we run k tests, one for
                                                                     each of the possible keys. This comes at the cost of only a
       2.   Sort the vocabulary so l(t) is in descending or-
                                                                     minor decrease in power, as we need to correct for multiple
            der. Set k = 0, the index of the most likely
                                                                     hypotheses, for example via Bonferroni correction. When
            token.
                                                                     γ = .5 (half the vocabulary is colored green), lists should
       3.   Temporarily set s(t) to be the kth token in the          further be constructed so that each word is green for k/2 of
            vocabulary. Compute                                      the keys and red for the other k/2. In this way, the lists can
                                                                     no longer be discovered by brute forced frequency analysis,
                 Hi = FK (s(t) , s(t−i) ) for 1 ≤ i ≤ h.             as there is no observable bias when averaging over a large
                                                                     number of separately generated strings.
       4.   Set i⋆ = arg mini>0 Hi .
                                                                     6. Experiments
       5. Using Hi⋆ as a seed, produce a random bit to
          decide if token k is on the green or red list.             In this section we explore the behavior of the watermark us-
    if green list is chosen then                                     ing the OPT-1.3B model (Zhang et al., 2022). We measure
       keep s(t) and continue.                                       watermark strength using the rate of type-I errors (human
                                     (t)     (t)
    else if red list is chosen, and lk+1 < l0 − δ, then              text falsely flagged as watermarked) and type-II errors (wa-
                                                                     termarked text not detected).
       choose s(t) to be the most likely (k = 0) token,
       which is in the red list, and continue.                       We implement the proposed watermark using the Pytorch
    else                                                             backend of the Huggingface library (Wolf et al., 2020).
       set k ← k + 1, goto to step 3.                                The generate API provides useful abstractions, includ-
    end if                                                           ing modules for warping the logit distribution that comes
  end for                                                            out of the language model. We generate red lists using the
                                                                     torch random number generator and one previous token as
                                                                     described in Section 3.
When a wider window h is desired, more complex, robust               Datasets and Prompts. To simulate a variety of realistic
watermarking rules can achieve security against brute-force          language modeling scenarios we slice and dice a random
attacks without attack amplification. We describe such a rule        selection of texts from the news-like subset of the C4 dataset
in Algorithm 3. Here, the red list for s(t) depends on itself,       (Raffel et al., 2019). For each random string, we trim a
                                               ⋆
and additionally on one prior token s(t−i ) chosen using a           fixed length of tokens from the end and treat them as a
pseudo-random rule. To satisfy this self-hash condition, we          “baseline” completion. The remaining tokens are a prompt.
iteratively test different tokens as s(t) , from highest logit to    For the experimental runs using multinomial sampling, we
least logit, until the red list rule is satisfied. If, during this   pull examples from the dataset until we achieve at least 500
search, the logit of the test token falls by more than δ, we         of generations with length T = 200 ± 5 tokens. In the runs
give up and accept the token in the red list with largest logit.     using greedy and beam search decoding, we suppress the
Algorithm 3 has several nice security properties. When one           EOS token during generation to combat the tendency of
of the prior h tokens is changed, the watermark at position          beam search to generate short sequences. We then truncate
t changes with probability only 1/h. As such, this rule is           all sequences to T = 200. A larger oracle language model
free of attack amplification; in expectation, a change to a          (OPT-2.7B) is used to compute perplexity (PPL) for the
token results in one additional red list token.1 Like the naive      generated completions and for the human baseline.
method with h = 2, there are |V|2 unique red lists, but now          Watermark Strength vs Text Quality. One can achieve
the choice of the index i⋆ depends on combinations of s(t)           a very strong watermark for short sequences by choosing
and all h tokens before it, which hides the choice of tokens         a small green list size γ and a large green list bias δ. How-
   1
     When γ = .5, the flipped token is in the red list 1/2 of        ever, creating a stronger watermark may distort generated
the time, and one of the h downstream red lists is expected to       text. Figure 2 (left) shows the tradeoff between watermark
randomize, resulting in another 1/2 red list token.
                                                                                     A Watermark for Large Language Models. Page 8 of 13.

                                                                                                                                                                   16
                                                                                                     δ = 10.0
                                         40
                                                                                                     δ = 5.0                                                       14
                                         35                                                          δ = 2.0
                                                                                                     δ = 1.0                                                       12
                                                                                                                            0.1
                                         30                                                          δ = 0.0
                                                                                                                                                                                                                                                         8




                    z-score (better →)                                                                                                        z-score (better →)
                                                                                                                            0.25                                   10
                                         25


                                                                                                                                                                                                                                                             Num Beams
                                                                                                                                                                    8
                                         20                                                                                 0.5 γ                                                                                                                        4

                                                                                                                                                                    6               δ = 10.0
                                         15                                                                                 0.75
                                                                                                                                                                                    δ = 5.0
                                         10                                                                                                                         4               δ = 2.0                                                              1
                                                                                                                            0.9
                                                                                                                                                                                    δ = 1.0
                                          5                                                                                                                         2               δ = 0.5
                                                                                                                                                                                    δ = 0.1
                                          0                                                                                                                         0               δ = 0.0

                                                  13      12     11 10    9    8    7    6           5        4    3                                                    2.0          1.8          1.6       1.4        1.2                       1.0
                                                                Oracle Model PPL (better →)                                                                                                Oracle Model PPL (better →)

Figure 2. The tradeoff between average z-score and language model perplexity for T = 200 ± 5 tokens. (left) Multinomial sampling.
(right) Greedy and beam search with 4 and 8 beams for γ = .5. Beam search promotes higher green list usage and thus larger z-scores
with smaller impact to model quality (perplexity, PPL).

                                                                                                                                                                                                          25
                                          δ : 5.0, γ : 0.1                                                         δ : 10.0, γ : 0.25                                                                               δ : 10.0, γ : 0.25
           30                             δ : 5.0, γ : 0.25                                                        δ : 5.0, γ : 0.25                                                                                δ : 5.0, γ : 0.25
                                          δ : 5.0, γ : 0.5                                           20            δ : 2.0, γ : 0.25                                                                      20        δ : 2.0, γ : 0.25
           25                             δ : 5.0, γ : 0.75                                                        δ : 1.0, γ : 0.25                                                                                δ : 1.0, γ : 0.25
                                          δ : 5.0, γ : 0.9                                                         δ : 0.5, γ : 0.25                                                                                δ : 0.5, γ : 0.25
           20                                                                                        15                                                                                                   15

 z-score   15                                                                              z-score                                                                                              z-score
                                                                                                     10                                                                                                   10
           10
                                                                                                      5                                                                                                    5
            5

            0                                                                                         0                                                                                                    0
                0                        25      50       75     100     125   150   175                  0       25      50       75     100                       125       150    175                       0   25     50       75     100   125    150         175   200
                                                                     T                                                                    T                                                                                                T

                                                               (a)                                                                      (b)                                                                                              (c)
Figure 3. The average z-score as a function of T the token length of the generated text. (a) The dependence of the z-score on the green
list size parameter γ, under multinomial sampling. (b) The effect of δ on z-score, under multinomial sampling. (c) The impact of the
green list size parameter γ on the z-score, but with greedy decoding using 8-way beam search.

strength (z-score) and text quality (perplexity) for various                                                                                          dicts that the type I and type II error rates of the watermark
combinations of watermarking parameters. We compute                                                                                                   should decay to zero as the sequence length T increases.
results using 500 ± 10 sequences of length T = 200 ± 5                                                                                                Figure 3 shows the strength of the watermark, measured
tokens for each parameter choice. Interestingly, we see that                                                                                          using the average z-score over samples, as T sweeps from 2
a small green list, γ = .1 is pareto-optimal.                                                                                                         to 200. Curves are shown for various values of δ and γ. The
                                                                                                                                                      left two charts use multinomial sampling, while the right
In addition to these quantitative results, we show exam-
                                                                                                                                                      chart uses 8-way beam search and γ = .25. Once again, we
ples of real prompts and watermarked outputs in Table 1 to
                                                                                                                                                      see the power of the beam search in achieving high green
provide a qualitative sense for the behavior of the test statis-
                                                                                                                                                      list ratios; even for the moderate bias of δ = 2, an average
tic and quality measurement on different kinds of prompts.
                                                                                                                                                      z-score greater than 5 is achieved for as few as 35 tokens.
Additional examples are compiled in Appendix A.1.
                                                                                                                                                     Performance and Sensitivity for Multinomial Sampling.
Ironing in the Watermark with Beam Search. Figure 2
                                                                                                                                                     To show the sensitivity of the resulting hypothesis test based
(right) shows the tradeoff between watermark strength and
                                                                                                                                                     on the observed z-scores, we provide a table of error rate for
accuracy when beam search is used. Beam search has a
                                                                                                                                                     various watermarking parameters in Table 2. We also sweep
synergistic interaction with the soft watermarking rule. Par-
                                                                                                                                                     a range of thresholds in ROC charts in Figure 4. We further
ticularly when 8 beams are used, the points in Figure 2 form
                                                                                                                                                     report detection performance and error rates for various
an almost vertical line, showing very little perplexity cost to
                                                                                                                                                     cutoffs in Appendix C, and provide a comparison between
achieve strong watermarking.
                                                                                                                                                     empirical z-scores and theoretical predictions. Note that
Watermark Strength vs Number of Tokens. Theory pre-                                                                                                  no type-I (false positive) errors were observed for any run
                                                                                                        A Watermark for Large Language Models. Page 9 of 13.

                      1.0                                                                        1.0                                                                               1.0                                                                                       1.0



                      0.8                                                                        0.8                                                                               0.9                                                                                       0.9




 True Positive Rate                                                         True Positive Rate                                                                True Positive Rate                                                                        True Positive Rate
                      0.6                                                                        0.6                                                                               0.8                                                                                       0.8
                                                                                                                                                                                                        δ : 10.0, γ : 0.5, AUC:1.000, PPL:11.6                                                    δ : 10.0, γ : 0.5, AUC:1.000, PPL:1.2
                                                                                                                                                                                                        δ : 10.0, γ : 0.25, AUC:1.000, PPL:12.4                                                   δ : 10.0, γ : 0.25, AUC:1.000, PPL:1.2
                                                                                                                                                                                                        δ : 5.0, γ : 0.5, AUC:1.000, PPL:9.1                                                      δ : 5.0, γ : 0.5, AUC:1.000, PPL:1.2
                      0.4                                                                        0.4                                                                               0.7                  δ : 5.0, γ : 0.25, AUC:1.000, PPL:10.7                               0.7                  δ : 5.0, γ : 0.25, AUC:1.000, PPL:1.3
                                                                                                                                                                                                        δ : 2.0, γ : 0.5, AUC:0.998, PPL:6.2                                                      δ : 2.0, γ : 0.5, AUC:0.999, PPL:1.2
                                                                                                                                                                                                        δ : 2.0, γ : 0.25, AUC:0.998, PPL:6.6                                                     δ : 2.0, γ : 0.25, AUC:1.000, PPL:1.3
                      0.2                                                                        0.2                                                                               0.6                  δ : 1.0, γ : 0.5, AUC:0.985, PPL:5.4                                 0.6                  δ : 1.0, γ : 0.5, AUC:0.987, PPL:1.2
                                                                                                                                                                                                        δ : 1.0, γ : 0.25, AUC:0.989, PPL:5.5                                                     δ : 1.0, γ : 0.25, AUC:0.977, PPL:1.2
                                                                                                                                                                                                        δ = 0, PPL: 5.1                                                                           δ = 0, PPL: 1.2
                      0.0                                                                        0.0                                                                               0.5                                                                                       0.5
                            0.0   0.2    0.4           0.6    0.8     1.0                              0.0       0.2       0.4           0.6    0.8     1.0                                     10−2                    10−1                      100                                    10−2                    10−1                      100
                                        False Positive Rate                                                               False Positive Rate                                                          False Positive Rate                                                                      False Positive Rate


                                          (a)                                                                               (b)                                                                          (c)                                                                                      (d)
Figure 4. ROC curves with AUC values for watermark detection. Several choices of watermark parameter δ are shown for (a) multi-
nomial sampling and (b) greedy decoding with 8-way beam search. (c,d) The same charts with semilog axes. Higher δ values achieve
stronger performance, but additionally we see that for a given δ, the beam search allows the watermark to capture slightly more AUC
than the corresponding parameters under the multinomial sampling scheme.

                                                                                                                                                        z=4.0                                                                                       z=5.0
                                             sampling                δ                                       γ         count          FPR         TNR                                TPR         FNR                 FPR               TNR                                         TPR      FNR
                                             m-nom.                 1.0                           0.50                  506              0.0          1.0                          0.767        0.233                   0.0                1.0                                 0.504      0.496
                                             m-nom.                 1.0                           0.25                  506              0.0          1.0                          0.729        0.271                   0.0                1.0                                 0.482      0.518
                                             m-nom.                 2.0                           0.50                  507              0.0          1.0                          0.984        0.016                   0.0                1.0                                 0.978      0.022
                                             m-nom.                 2.0                           0.25                  505              0.0          1.0                          0.994        0.006                   0.0                1.0                                 0.988      0.012
                                             m-nom.                 5.0                           0.50                  504              0.0          1.0                          0.996        0.004                   0.0                1.0                                 0.992      0.008
                                             m-nom.                 5.0                           0.25                  503              0.0          1.0                          1.000        0.000                   0.0                1.0                                 0.998      0.002
                                             8-beams                1.0                           0.50                  495              0.0          1.0                          0.873        0.127                   0.0                1.0                                 0.812      0.188
                                             8-beams                1.0                           0.25                  496              0.0          1.0                          0.819        0.181                   0.0                1.0                                 0.770      0.230
                                             8-beams                2.0                           0.50                  496              0.0          1.0                          0.992        0.008                   0.0                1.0                                 0.984      0.016
                                             8-beams                2.0                           0.25                  496              0.0          1.0                          0.994        0.006                   0.0                1.0                                 0.990      0.010
                                             8-beams                5.0                           0.50                  496              0.0          1.0                          1.000        0.000                   0.0                1.0                                 1.000      0.000
                                             8-beams                5.0                           0.25                  496              0.0          1.0                          1.000        0.000                   0.0                1.0                                 1.000      0.000

Table 2. Empirical error rates for watermark detection using multinomial sampling and beam search. Each row is averaged over ∼ 500
generated sequences of length T = 200 ± 5. A maximum of one type-I (false positive) error was observed for any given run. All soft
watermarks at δ = 2.0 incur at most 1.6% (8/500) type-II error at z = 4. No type-II errors occurred for the hardest watermarks with
δ = 10.0 and γ = 0.25.

shown in the error tables (see the columns of 0.0’s                                                                                                                                      kens. Text deletion removes tokens from the generated text,
                                                                                                                                                                                         potentially removing tokens in the green list and modifying
7. Attacking the watermark                                                                                                                                                               downstream red lists. This attack increases the monetary
                                                                                                                                                                                         costs of generation, as the attacker is “wasting” tokens, and
Like any software tool, care must be taken when implement-                                                                                                                               may reduce text quality due to effectively decreased LM
ing a watermark and watermark detector so that security is                                                                                                                               context width. Text substitution swaps one token with
maintained. Otherwise, an adversarial user may modify text                                                                                                                               another, potentially introducing one red list token, and pos-
to add red list tokens, and thus avoid detection. In many                                                                                                                                sibly causing downstream red listing. This attack can be
cases, simple attacks can be avoided by properly normal-                                                                                                                                 automated through dictionary or LM substitution, but may
izing text before hashes are computed. We now discuss a                                                                                                                                  reduce the quality of the generated text.
range of attacks that we are currently aware of, and meth-
                                                                                                                                                                                         Below we catalog a range of attacks that fall into these
ods to mitigate them. We assume a threat model in which
                                                                                                                                                                                         categories.
an attacker must create watermark-free text using a com-
bination of a private watermarked model and other public                                                                                                                                 Paraphrasing Attacks. A baseline substitution attack is
models, but the public models are much weaker than the                                                                                                                                   manual paraphrasing by the human attacker. This attack
watermarked model. We only consider attacks that maintain                                                                                                                                is technically outside the threat model we are interested
text of quality similar to the raw private model.                                                                                                                                        in, as it requires extensive human intervention. Note that,
                                                                                                                                                                                         especially on longer text fragments such as essays, a few
Three types of attacks are possible. Text insertion attacks
                                                                                                                                                                                         sentences that are partially or not at all paraphrased can be
add additional tokens after generation that may be in the red
                                                                                                                                                                                         sufficient to trigger watermark detection at a statistically
list and may alter the red list computation of downstream to-
                                                                                                                                                                                         significant threshold.
                                     A Watermark for Large Language Models. Page 10 of 13.




Figure 5. Left: The “Emoji Attack” of Goodside (2023) shown on the chatGPT web API on Dec15th 2022. After generation, the
attacker can remove the emoji tokens, which randomizes the red lists of subsequent non-emoji tokens. For simplicity we show this
attack on a word-level basis, instead of the token level. Right: A more complicated character substitution attack, also against chatGPT.
This attack can defeat watermarks, but with a notable reduction in language modeling capability.

A more scalable version of this attack is to use automated            tion attacks can be multiplied through homoglyph attacks
paraphrasing. An attacker that has access to a public lan-            (Gabrilovich & Gontmakher, 2002). Homoglyphs attacks
guage model can use this model to rephrase the output of the          are based on the fact that unicode characters are not unique,
generated model. We provide an experimental evaluation                with multiple unicode IDs resolving to the same (or a very
of this attack in Section 7.1. Here, it is crucial to note the        similar-looking) letter. This breaks tokenization, for ex-
trade-off that an attacker is making: The attacker is using           ample the word Lighthouse (two tokens) expands to 9
a weaker paraphrasing model to modify the text, reducing              different tokens if i and s are replaced with their equivalent
both watermark strength and text fluency. If the attacker             Cyrillic unicode characters. Security against Homoglyph
had an equally strong language model at hand, there would             and tokenization attacks can be maintained using input nor-
be no need to use the watermarked API, the attacker could             malization before the text is tested for watermarks, for exam-
generate their own text.                                              ple via canonicalization as in Helfrich & Neff (2012). Oth-
                                                                      erwise, simple replacements of characters with their homo-
Discreet Alterations. An attacker could make small al-
                                                                      glyphs could break enough tokens to remove the watermark.
terations, adding additional whitespaces, or misspelling a
few words to impact the computation of the hash. A well-              Likewise, there are zero-width joiner/non-joiner unicode
constructed watermark should normalize text to ignore ex-             characters that encode zero-width whitespace and hence are
plicit whitespaces when computing the hash. Changing the              effectively invisible in most languages. Like homoglyphs,
spelling of many words is likely to severely degrade the              these characters must be removed through canonicalization
quality of text. When implemented carefully, surface level            (Pajola & Conti, 2021; Boucher et al., 2022).
alterations should not pose a serious threat to a watermark.
                                                                      Generative Attacks. Generative attacks abuse the capabil-
Tokenization Attacks.. An attacker can modify text                    ity of large language models for in-context learning, and
so that sub-word tokenization of a subsequent word                    prompt the model to change its output in a predictable and
changes. For example (again with BPE), if the text                    easily reversible way. For example, the Emoji attack of
fragment life.\nVerrilius is modified to life.                        Goodside (2023) proceeds by prompting the model to gen-
Verrilius (i.e. \n is replaced), then the tokenization of             erate an emoji after every token, see Figure 5, left. These
the succeeding word also switches from V err ili us to                emojis can be removed, randomizing the red list for sub-
Ver r ili us. This results in more red list tokens than               sequent tokens. More broadly, all attacks that prompt the
one would expect from a single insertion. The attack can              model to change its output “language” in a predictable way
contribute to the effectiveness of a more powerful attack,            can potentially cause this, for example prompting the model
but most tokens in a default sentence will not be vulnerable.         to replace all letters a with e, see Figure 5, right. Or, as a
                                                                      reverse homoglyph attack, prompting the model to “switch
Homoglyph and Zero-Width Attacks. This is a special
                                                                      the letter i with i”, where the second i is a Cyrillic letter.
case of the discreet alteration attack. The effect of tokeniza-
                                                      A Watermark for Large Language Models. Page 11 of 13.

                                                                                         is performed via inference using a multi-million parameter
                       1.0                                                               language model. While this is roughly a third the size of the
                                                                                         target model, it means that the attack incurs an associated
                                                                                         cost per step implying that a base level of efficiency with
                       0.8                                                               respect to model calls would be desired in practice.
                                                                                         In our experiment, we adopt T5-Large (Raffel et al., 2020)


  True Positive Rate
                       0.6
                                                                                         as the replacement model and iteratively select and replace
                                                                                         tokens until the attacker either reaches the budget, or no
                       0.4                                                               more suitable replacement candidates are returned.
                                                  unattacked, AUC:0.998, PPL:6.3         Details of the T5 Span Attack. We tokenize the water-
                                                   = 0.1, AUC:0.988, PPL:13.1
                       0.2                                                               marked text using the T5 tokenizer. Then, while fewer
                                                   = 0.3, AUC:0.954, PPL:21.2
                                                   = 0.5, AUC:0.838, PPL:28.4           than εT successful replacements have been performed or a
                                                   = 0.7, AUC:0.696, PPL:33.9           maximal iteration count is reached:
                       0.0
                             0.0   0.2    0.4           0.6        0.8             1.0
                                         False Positive Rate
                                                                                           1. Randomly replace one word from the tokenization with
                                                                                              a <mask>.
                                                                                           2. Pass the region of text surrounding the mask token
Figure 6. ROC curves for watermark detection under attack via
                                                                                              to T5 to obtain a list of k = 20 candidate replace-
the T5 Attack detailed in Section 7.1, with various replacement
budgets ε. The initial, unattacked watermark is a γ = 0.5, δ =                                ment token sequences via a 50-way beam search, with
2.0 soft watermark generated using multinomial sampling. The                                  associated scores corresponding to their likelihood.
attack achieves a high level of watermark degradation, but only                            3. Each candidate is decoded into a string. If one of the
at ε = 0.3, which costs the attacker an average of ∼ 15 points of                             k candidates returned by the model is not equal to the
perplexity compared the PPL of the original watermarked text.                                 original string corresponding to the masked span, then
                                                                                              the attack succeeds, and the span is replaced with the
These attacks are the strongest tools against watermarking                                    new text.
to our knowledge, but also require a strong LM with the
                                                                                         After attacking a set of 500 sequences of length T = 200±5
capacity to follow the prompted rule without a loss in output
                                                                                         token sequences this way, we compute updated z-scores and
quality. Additionally, this increases the cost of text gener-
                                                                                         tabulate error rates (Table 8 in the Appendix). We also
ation by requiring more tokens than usual to be generated
                                                                                         generate ROC plots for a range of ε budgets. While this
and reducing effective context width.
                                                                                         attack is effective at increasing the number of red list tokens
A defense against these attacks is to include negative                                   in the text, as shown in Figure 6, we only measure a decrease
examples of such prompts during finetuning, training                                     in watermark strength of 0.01 AUC when ε = 0.1. While
the model to reject these requests. Note that instruction                                the watermark removal is more successful at a larger budget
finetuning is already common (for example in ChatGPT) for                                of 0.3, the average PPL of attacked sequences increases by
other categories of malicious prompts, using reinforcement                               3× in addition to requiring more model calls.
learning protocols (RLHF) (Christiano et al., 2017; Ouyang
et al., 2022; Bai et al., 2022).
                                                                                         8. Related Work
7.1. Degradation Under Attack: Span Replacement                                          The idea of watermarking, defined as unseen modifications
     Using a LM                                                                          to data that hide identifying information, has a long
                                                                                         history. However, watermarking of digital text has been
We study a realistic black-box attack by attempting to re-                               considered challenging in the past, due to its discrete
move the presence of the watermark by replacing spans in                                 nature (Katzenbeisser & Petitcolas, 2000). Watermarking
the original output text using another language model. We                                is considered easier for continuous-valued data, where
treat the watermark algorithm as if it is private, mocking                               watermarks can be encoded with a variety of well-studied
seclusion behind an API. The attacker does not have access                               strategies (Petitcolas et al., 1999; Zhu et al., 2018; Lu et al.,
to the locations of green list tokens and instead tries to mod-                          2021; Boenisch, 2021).
ify the text through token replacement at random indices
until a certain word replacement budget, ε, is reached. The                              In the following, we note that watermarking, as a method
budget constraint maintains a level semantic similarity be-                              that encodes enough information to identify the source of a
tween the original watermarked text and the attacked text,                               text fragment, is strictly a subset of steganography, the task
otherwise the “utility” of the original text for its intended                            of embedding arbitrary hidden information into data.
task may be lost. Also, each span replacement in the attack
                                   A Watermark for Large Language Models. Page 12 of 13.

Watermarking Natural Language. Early approaches to                Recently, Aaronson (2022) announced that he is studying
watermarking natural text in digital form in Atallah et al.       cryptographic approaches to watermarking in collaboration
(2001; 2003) pose a similar problem with similar desiderata       with OpenAI. Their preliminary method is based only on
as in our setting, except targeted towards classical models.      biasing of the LM output, as opposed to complete determina-
Given a string of text s, Atallah et al. (2001) propose to gen-   tion as in Fang et al. (2017). While details are not currently
erate text s′ with the properties that s′ has similar meaning,    available, the description suggests that hashing of n-gram
contains a watermark with an extremely small false-positive       sequences is involved. We hope to extend our comparison
rate that is not readable by a party without knowledge of the     to this work when more information becomes available.
secret key that generated the watermark, is hard to remove
                                                                  Note that a separate line of work investigates watermarking
through editing of s′ and is further detectable without knowl-
                                                                  model parameters themselves. This would not be used to
edge of s (or the scheme generating s). The actual steganog-
                                                                  watermark model output (as in this work), but to defend
raphy scheme described therein is limited by its rule-based
                                                                  against model stealing (Adi et al., 2018; Boenisch, 2021).
understanding of natural text to modifications of parsed syn-
                                                                  Approaches, such as Gu et al. (2022), implant backdoor trig-
tactic tree structures. Finally, the watermark can be read by
                                                                  gers through a finetuning process to cause biased responses
reconstructing the tree structure, with the chance of a false-
                                                                  to specific inputs, a behavior detectable at verification time.
positive for a watermark of w bits vanishing quickly at 2−w .
                                                                  In contrast to other currently published works, we want
Rule-based watermarks were further developed in a series of
                                                                  to focus on strategies that are simultaneously minimally
works (Chiang et al., 2004; Topkara et al., 2006a;b; Meral
                                                                  restrictive to a language model, leverage the LMs own un-
et al., 2009; Venugopal et al., 2011) with variants also em-
                                                                  derstanding of natural text, require no usage of the LM to
bedding watermarks based on synonym tables instead of
                                                                  decode the watermark, and can be theoretically analyzed
only parse trees. Early developments were summarized in
                                                                  and validated.
Jalil & Mirza (2009), but strong watermarks significantly
degraded the text quality due to the limited flexibility of       Post-hoc Detection. An alternative to watermarking is to
language models at the time.                                      develop detection models that perform a post-hoc analysis
                                                                  of machine-generated text, for example using language
While approaches via hierarchical language models in Wil-
                                                                  model features or finetuning existing large language models
son et al. (2014) still required human interactions, the
                                                                  to behave as detectors (Zellers et al., 2019; Tan et al., 2020),
emergence of modern neural language models (Vaswani
                                                                  see an overview in Jawahar et al. (2020). These detectors
et al., 2017; Devlin et al., 2019) also allowed for improved
                                                                  work because LMs still leave detectable signals in generated
watermarking/steganography (Fang et al., 2017; Ziegler
                                                                  text. Implementation details, such as sampling strategies,
et al., 2019; Dai & Cai, 2019; He et al., 2022a;b). Fang
                                                                  can be reverse-engineered from text (Tay et al., 2020).
et al. (2017) propose such a neural steganography approach
                                                                  However, detection approaches are slowly losing ground
where, to encode a message of w bits, the message is first
                                                                  as LM capabilities increase, for example Gambini et al.
separated into blocks of length b. Then, the vocabulary V
                                                                  (2022) note that a range of detection strategies for GPT-2
of a language model is partitioned at random into disjoint
                                                                  already struggle with GPT-3. Further, known detectors
sets of size |V |/2b . A generative LM can then encode the
                                                                  are also vulnerable to adversarial attacks that degrade their
message by generating only a token from the “allowed” set
                                                                  functionality (Wolff & Wolff, 2022).
at each position. However, this hard rule reduces the quality
of generated text, boxing the LM into only a small selection      While efforts to provide strong detectors continue, as in
of valid tokens at every step. Other approaches, such as          Tian (2023), ultimately language model progress may make
Ueoka et al. (2021) use mask-infilling models such as BERT        detection infeasible. All post-hoc detection methods require
to edit already-generated text for the purpose of steganogra-     the LM to be significantly biased away from human text in
phy. Finally, Abdelnabi & Fritz (2021) design an end-to-end       some measurable way, such as low variation in perplexity
system where both encoding and decoding are handled by            across sentences (Tian, 2023). Even for current LLMs, this
text-to-text language models that are trained adversarially.      margin might be small. This is already problematic, as
                                                                  detection schemes that operate within this small margin
With similar motivation to our proposal, Kaptchuk et al.
                                                                  are susceptible to labeling human text as false-positive, a
(2021) constructs a framework that adapts traditional public-
                                                                  concern that is especially pressing for people who produce
key cryptographic steganography specifically for “natural”
                                                                  unusual text, such as a non-native speakers, and people
comunication channels like text using generative models.
                                                                  who use computer tools to assist them in writing. Such
However, their method, Meteor, relies on a synchronized
                                                                  populations might be especially at risk for false-positives,
model framework where the sender and receiver agree on
                                                                  which could lead to academic problems if these detectors
a shared generative model used to embed and decode the
                                                                  are used in schools (Butoi, 2023).
hidden bits of information being sent.
                                           A Watermark for Large Language Models.

The watermarking scheme we propose is designed so that            References
false positives are statistically improbable, regardless of the
                                                                  Aaronson, S. My AI Safety Lecture for UT Effec-
writing patterns of any given human.
                                                                    tive Altruism, November 2022. URL https://
9. Conclusion                                                       scottaaronson.blog/?p=6823.

The presented watermark has a number of nice properties           Abdelnabi, S. and Fritz, M. Adversarial Watermark-
that make it a practical choice: the watermark is computa-          ing Transformer: Towards Tracing Text Provenance
tionally simple to verify without access to the underlying         with Data Hiding. In 2021 IEEE Symposium on Secu-
model, false positive detections are statistically improbable,      rity and Privacy (SP), pp. 121–140, May 2021. doi:
and the watermark degrades gracefully under attack. Fur-           10.1109/SP40001.2021.00083.
ther, the proposed scheme can be retro-fitted to any existing     Adi, Y., Baum, C., Cisse, M., Pinkas, B., and Keshet, J.
model that generates text via sampling from a next token           Turning your weakness into a strength: Watermarking
distribution, without retraining. Note, however, that careful       deep neural networks by backdooring. In Proceedings
implementation and instruction tuning against generative            of the 27th USENIX Conference on Security Symposium,
attacks may be required for very large models.                      SEC’18, pp. 1615–1631, USA, August 2018. USENIX
There is one more important property of the proposed               Association. ISBN 978-1-931971-46-1.
method that we have not discussed: The z-statistic used           Atallah, M. J., Raskin, V., Crogan, M., Hempelmann, C.,
to detect the watermark depends only on the green list size         Kerschbaum, F., Mohamed, D., and Naik, S. Natural
parameter γ and the hash function for generating green lists.       Language Watermarking: Design, Analysis, and a Proof-
There is no dependence on δ or any other factor related to          of-Concept Implementation. In Moskowitz, I. S. (ed.),
how the green list is enforced. For this reason, one can            Information Hiding, Lecture Notes in Computer Science,
deploy the watermark using context-specific δ choices or            pp. 185–200, Berlin, Heidelberg, 2001. Springer. ISBN
green list enforcement rules for different kinds of text (e.g.,     978-3-540-45496-0. doi: 10.1007/3-540-45496-9 14.
prose vs code, or small vs large models) while using the
same downstream watermark detector. One can also change           Atallah, M. J., Raskin, V., Hempelmann, C. F., Karahan,
a proprietary implementation of the watermarked sampling            M., Sion, R., Topkara, U., and Triezenberg, K. E. Nat-
algorithm without any need to change the detector. Finally,         ural Language Watermarking and Tamperproofing. In
the watermarking method could be turned on only in certain          Petitcolas, F. A. P. (ed.), Information Hiding, Lecture
contexts, for example when a specific user seems to exhibit         Notes in Computer Science, pp. 196–212, Berlin, Hei-
suspicious behavior.                                                delberg, 2003. Springer. ISBN 978-3-540-36415-3. doi:
                                                                    10.1007/3-540-36415-3 13.
There are still a number of remaining open questions re-
garding watermarking. For example, what kind of robust            Bai, Y., Kadavath, S., Kundu, S., Askell, A., Kernion, J.,
hashing rules are possible, and when are these rules prov-          Jones, A., Chen, A., Goldie, A., Mirhoseini, A., McK-
ably optimal? What is the best way to test for the watermark        innon, C., Chen, C., Olsson, C., Olah, C., Hernandez,
in a streaming context, or in a context where a short span          D., Drain, D., Ganguli, D., Li, D., Tran-Johnson, E.,
of watermarked text lives inside a longer non-watermarked           Perez, E., Kerr, J., Mueller, J., Ladish, J., Landau, J.,
span? Are there simple sensitivity bounds that are more             Ndousse, K., Lukosiute, K., Lovitt, L., Sellitto, M.,
accurate than those presented above for large δ and small           Elhage, N., Schiefer, N., Mercado, N., DasSarma, N.,
γ? We hope our present results are enough to convince read-         Lasenby, R., Larson, R., Ringer, S., Johnston, S., Kravec,
ers that watermarks could be a practical tool for combating         S., Showk, S. E., Fort, S., Lanham, T., Telleen-Lawton,
malicious uses of generative models, and we leave these             T., Conerly, T., Henighan, T., Hume, T., Bowman, S. R.,
additional questions for future research                            Hatfield-Dodds, Z., Mann, B., Amodei, D., Joseph, N.,
                                                                    McCandlish, S., Brown, T., and Kaplan, J. Consti-
10. Acknowledgements                                                tutional AI: Harmlessness from AI Feedback, Decem-
This work was made possible by the ONR MURI program,                ber 2022. URL https://www.anthropic.com/
DARPA GARD (HR00112020007), the Office of Naval Re-                 constitutional.pdf.
search (N000142112557), and the AFOSR MURI program.               Bender, E. M., Gebru, T., McMillan-Major, A., and
Commercial support was provided by Capital One Bank, the            Shmitchell, S. On the Dangers of Stochastic Parrots:
Amazon Research Award program, and Open Philanthropy.               Can Language Models Be Too Big?         In Proceed-
Further support was provided by the National Science Foun-          ings of the 2021 ACM Conference on Fairness, Ac-
dation (IIS-2212182), and by the NSF TRAILS Institute               countability, and Transparency, FAccT ’21, pp. 610–
(2229885).                                                          623, New York, NY, USA, March 2021. Association
                                        A Watermark for Large Language Models.

  for Computing Machinery. ISBN 978-1-4503-8309-7.               Computational Linguistics. doi: 10.18653/v1/P19-1422.
  doi: 10.1145/3442188.3445922. URL https://doi.                 URL https://aclanthology.org/P19-1422.
  org/10.1145/3442188.3445922.
                                                               Devlin, J., Chang, M.-W., Lee, K., and Toutanova, K. BERT:
Bergman, A. S., Abercrombie, G., Spruit, S., Hovy, D.,           Pre-training of Deep Bidirectional Transformers for Lan-
  Dinan, E., Boureau, Y.-L., and Rieser, V. Guiding the          guage Understanding. arXiv:1810.04805 [cs], May 2019.
  Release of Safer E2E Conversational AI through Value           URL http://arxiv.org/abs/1810.04805.
  Sensitive Design. In Proceedings of the 23rd Annual
                                                               Fang, T., Jaggi, M., and Argyraki, K. Generating Stegano-
  Meeting of the Special Interest Group on Discourse and
                                                                 graphic Text with LSTMs. In Proceedings of ACL
  Dialogue, pp. 39–52, Edinburgh, UK, September 2022.
                                                                 2017, Student Research Workshop, pp. 100–106, Vancou-
  Association for Computational Linguistics. URL https:
                                                                 ver, Canada, July 2017. Association for Computational
  //aclanthology.org/2022.sigdial-1.4.
                                                                 Linguistics. URL https://aclanthology.org/
Boenisch, F. A Systematic Review on Model Water-                 P17-3017.
  marking for Neural Networks. Frontiers in Big Data,
                                                               Foltýnek, T., Meuschke, N., and Gipp, B. Academic
  4, 2021. ISSN 2624-909X. doi: 10.3389/fdata.2021.
                                                                 Plagiarism Detection: A Systematic Literature Review.
  729663. URL https://www.frontiersin.org/
                                                                 ACM Computing Surveys, 52(6):112:1–112:42, October
  articles/10.3389/fdata.2021.729663.
                                                                 2019. ISSN 0360-0300. doi: 10.1145/3345317. URL
Boucher, N., Shumailov, I., Anderson, R., and Papernot, N.       https://doi.org/10.1145/3345317.
  Bad Characters: Imperceptible NLP Attacks. In 2022           Gabrilovich, E. and Gontmakher, A. The homograph at-
  IEEE Symposium on Security and Privacy (SP), pp. 1987–         tack. Communications of the ACM, 45(2):128, Febru-
  2004, May 2022. doi: 10.1109/SP46214.2022.9833641.             ary 2002. ISSN 0001-0782, 1557-7317. doi: 10.1145/
Butoi, V. Things like GPTZero are scary. I’m sure                503124.503156. URL https://dl.acm.org/doi/
  the creator didn’t have the intention, but the fact            10.1145/503124.503156.
  that it’s marketed as ”a solution to detecting AI writ-      Gambini, M., Fagni, T., Falchi, F., and Tesconi, M. On push-
  ten responses” even though there’s no evidence to              ing DeepFake Tweet Detection capabilities to the limits.
  show it works consistently and is nevertheless being           In 14th ACM Web Science Conference 2022, WebSci ’22,
  EMPLOYED by schools, is crazy., January 2023.                  pp. 154–163, New York, NY, USA, June 2022. Asso-
  URL https://twitter.com/VictorButoi/                           ciation for Computing Machinery. ISBN 978-1-4503-
  status/1614779846210752512.                                    9191-7. doi: 10.1145/3501247.3531560. URL https:
Chiang, Y.-L., Chang, L.-P., Hsieh, W.-T., and Chen, W.-         //doi.org/10.1145/3501247.3531560.
  C. Natural Language Watermarking Using Semantic              Goodside, R. There are adversarial attacks for that pro-
  Substitution for Chinese Text. In Kalker, T., Cox, I., and     posal as well — in particular, generating with emojis after
  Ro, Y. M. (eds.), Digital Watermarking, Lecture Notes         words and then removing them before submitting defeats
  in Computer Science, pp. 129–140, Berlin, Heidelberg,          it., January 2023. URL https://twitter.com/
  2004. Springer. ISBN 978-3-540-24624-4. doi: 10.1007/          goodside/status/1610682909647671306.
  978-3-540-24624-4 10.
                                                               Grinbaum, A. and Adomaitis, L.           The Ethical
Christiano, P., Leike, J., Brown, T. B., Martic, M., Legg,       Need for Watermarks in Machine-Generated Language.
  S., and Amodei, D. Deep reinforcement learning from            arxiv:2209.03118[cs], September 2022. doi: 10.48550/
  human preferences. arxiv:1706.03741[cs, stat], July            arXiv.2209.03118. URL http://arxiv.org/abs/
  2017. doi: 10.48550/arXiv.1706.03741. URL http:                2209.03118.
  //arxiv.org/abs/1706.03741.
                                                               Gu, C., Huang, C., Zheng, X., Chang, K.-W., and Hsieh,
Crothers, E., Japkowicz, N., and Viktor, H. Machine              C.-J. Watermarking Pre-trained Language Models with
  Generated Text: A Comprehensive Survey of Threat               Backdooring. arxiv:2210.07543[cs], October 2022. doi:
  Models and Detection Methods. arxiv:2210.07321[cs],           10.48550/arXiv.2210.07543. URL http://arxiv.
  November 2022. doi: 10.48550/arXiv.2210.07321. URL             org/abs/2210.07543.
  http://arxiv.org/abs/2210.07321.
                                                               He, X., Xu, Q., Lyu, L., Wu, F., and Wang, C. Pro-
Dai, F. and Cai, Z. Towards Near-imperceptible Stegano-          tecting Intellectual Property of Language Generation
  graphic Text. In Proceedings of the 57th Annual Meet-          APIs with Lexical Watermark. Proceedings of the
  ing of the Association for Computational Linguistics, pp.     AAAI Conference on Artificial Intelligence, 36(10):10758–
  4303–4308, Florence, Italy, July 2019. Association for        10766, June 2022a. ISSN 2374-3468. doi: 10.1609/
                                        A Watermark for Large Language Models.

  aaai.v36i10.21321. URL https://ojs.aaai.org/                   Invertible Neural Networks.     In Proceedings
  index.php/AAAI/article/view/21321.                             of the IEEE/CVF Conference on Computer Vi-
                                                                 sion and Pattern Recognition, pp. 10816–10825,
He, X., Xu, Q., Zeng, Y., Lyu, L., Wu, F., Li, J., and Jia,      2021.      URL https://openaccess.thecvf.
  R. CATER: Intellectual Property Protection on Text             com/content/CVPR2021/html/Lu_Large-
  Generation APIs via Conditional Watermarks. In Ad-             Capacity_Image_Steganography_Based_
  vances in Neural Information Processing Systems, Oc-           on_Invertible_Neural_Networks_CVPR_
  tober 2022b. URL https://openreview.net/                       2021_paper.html.
  forum?id=L7P3IvsoUXY.
                                                               Meral, H. M., Sankur, B., Sumru Özsoy, A., Güngör,
Helfrich, J. N. and Neff, R. Dual canonicalization: An          T., and Sevinç, E.       Natural language water-
  answer to the homograph attack. In 2012 eCrime                marking via morphosyntactic alterations.     Com-
  Researchers Summit, pp. 1–10, October 2012. doi:              puter Speech & Language, 23(1):107–125, January
 10.1109/eCrime.2012.6489517.                                   2009. ISSN 0885-2308. doi: 10.1016/j.csl.2008.04.
                                                                001. URL https://www.sciencedirect.com/
Jalil, Z. and Mirza, A. M. A Review of Digital Water-
                                                                science/article/pii/S0885230808000284.
   marking Techniques for Text Documents. In 2009 In-
   ternational Conference on Information and Multime-          Mirsky, Y., Demontis, A., Kotak, J., Shankar, R., Gelei, D.,
   dia Technology, pp. 230–234, December 2009. doi:             Yang, L., Zhang, X., Pintor, M., Lee, W., Elovici, Y., and
  10.1109/ICIMT.2009.11.                                        Biggio, B. The Threat of Offensive AI to Organizations.
                                                                Computers & Security, 124:103006, January 2023.
Jawahar, G., Abdul-Mageed, M., and Lakshmanan, V.S.,
                                                                ISSN 0167-4048. doi: 10.1016/j.cose.2022.103006.
  L. Automatic Detection of Machine Generated Text:
                                                                URL          https://www.sciencedirect.com/
  A Critical Survey.       In Proceedings of the 28th
                                                                science/article/pii/S0167404822003984.
  International Conference on Computational Linguis-
  tics, pp. 2296–2309, Barcelona, Spain (Online), De-          Muennighoff, N., Wang, T., Sutawika, L., Roberts, A., Bi-
  cember 2020. International Committee on Computa-              derman, S., Scao, T. L., Bari, M. S., Shen, S., Yong, Z.-X.,
  tional Linguistics. doi: 10.18653/v1/2020.coling-main.        Schoelkopf, H., et al. Crosslingual generalization through
  208. URL https://aclanthology.org/2020.                       multitask finetuning. arXiv preprint arXiv:2211.01786,
  coling-main.208.                                              2022.
Joshi, M., Choi, E., Weld, D. S., and Zettlemoyer, L. Trivi-   Ouyang, L., Wu, J., Jiang, X., Almeida, D., Wainwright,
  aqa: A large scale distantly supervised challenge dataset      C. L., Mishkin, P., Zhang, C., Agarwal, S., Slama, K.,
  for reading comprehension. In Proceedings of the 55th          Ray, A., Schulman, J., Hilton, J., Kelton, F., Miller, L.,
  Annual Meeting of the Association for Computational            Simens, M., Askell, A., Welinder, P., Christiano, P., Leike,
  Linguistics, Vancouver, Canada, July 2017. Association        J., and Lowe, R. Training language models to follow
  for Computational Linguistics.                                 instructions with human feedback. arxiv:2203.02155[cs],
                                                                 March 2022. doi: 10.48550/arXiv.2203.02155. URL
Kaptchuk, G., Jois, T. M., Green, M., and Rubin, A. D. Me-
                                                                 http://arxiv.org/abs/2203.02155.
  teor: Cryptographically secure steganography for realistic
  distributions. In Proceedings of the 2021 ACM SIGSAC         Pajola, L. and Conti, M. Fall of Giants: How popular
  Conference on Computer and Communications Security,            text-based MLaaS fall against a simple evasion attack. In
  pp. 1529–1548, 2021.                                           2021 IEEE European Symposium on Security and Privacy
                                                                 (EuroS&P), pp. 198–211, September 2021. doi: 10.1109/
Katzenbeisser, S. and Petitcolas, F. A. Information Hiding       EuroSP51992.2021.00023.
 Techniques for Steganography and Digital Watermarking.
  Artech House, Inc., USA, 1st edition, 2000. ISBN 978-1-      Petitcolas, F., Anderson, R., and Kuhn, M. Information
  58053-035-4.                                                   hiding-a survey. Proceedings of the IEEE, 87(7):1062–
                                                                 1078, July 1999. ISSN 1558-2256. doi: 10.1109/5.
Liu, Y., Ott, M., Goyal, N., Du, J., Joshi, M., Chen, D.,        771065.
  Levy, O., Lewis, M., Zettlemoyer, L., and Stoyanov,
  V. RoBERTa: A Robustly Optimized BERT Pretrain-              Radford, A., Wu, J., Child, R., Luan, D., Amodei, D., and
  ing Approach. arXiv:1907.11692 [cs], July 2019. URL            Sutskever, I. Language Models are Unsupervised Multi-
  http://arxiv.org/abs/1907.11692.                               task Learners. OpenAI, pp. 24, 2019.

Lu, S.-P., Wang, R., Zhong, T., and Rosin, P. L.               Radford, A., Kim, J. W., Xu, T., Brockman, G., McLeavey,
  Large-Capacity Image Steganography Based on                    C., and Sutskever, I. Robust Speech Recognition via
                                            A Watermark for Large Language Models.

  Large-Scale Weak Supervision. arxiv:2212.04356[cs,                Topkara, M., Riccardi, G., Hakkani-Tür, D., and
  eess], December 2022. doi: 10.48550/arXiv.2212.04356.               Atallah, M. J. Natural language watermarking: Chal-
  URL http://arxiv.org/abs/2212.04356.                                lenges in building a practical system. In Security,
                                                                      Steganography, and Watermarking of Multimedia
Raffel, C., Shazeer, N., Roberts, A., Lee, K., Narang, S.,            Contents VIII, volume 6072, pp. 106–117. SPIE,
  Matena, M., Zhou, Y., Li, W., and Liu, P. J. Exploring              February 2006a. doi: 10.1117/12.643560. URL
  the limits of transfer learning with a unified text-to-text         https://www.spiedigitallibrary.org/
  transformer. arXiv e-prints, 2019.                                  conference-proceedings-of-spie/6072/
                                                                      60720A/Natural-language-watermarking-
Raffel, C., Shazeer, N., Roberts, A., Lee, K., Narang, S.,
                                                                      challenges-in-building-a-practical-
  Matena, M., Zhou, Y., Li, W., and Liu, P. J. Exploring
                                                                      system/10.1117/12.643560.full.
  the Limits of Transfer Learning with a Unified Text-to-
  Text Transformer. arXiv:1910.10683 [cs, stat], July 2020.         Topkara, U., Topkara, M., and Atallah, M. J. The hiding
  URL http://arxiv.org/abs/1910.10683.                                virtues of ambiguity: Quantifiably resilient watermark-
                                                                      ing of natural language text through synonym substitu-
Schulman, J., Zoph, B., Kim, C., Hilton, J., Menick, J.,
                                                                      tions. In Proceedings of the 8th Workshop on Multi-
  Weng, J., Uribe, J. F. C., Fedus, L., Metz, L., Pokorny,
                                                                      media and Security, MM&amp;Sec ’06, pp. 164–174,
  M., Gontijo-Lopes, R., Zhao, S., Vijayvergiya, A., Sigler,
                                                                      New York, NY, USA, September 2006b. Association
  E., Perelman, A., Voss, C., Heaton, M., Parish, J., Cum-
                                                                      for Computing Machinery. ISBN 978-1-59593-493-2.
  mings, D., Nayak, R., Balcom, V., Schnurr, D., Kaftan,
                                                                      doi: 10.1145/1161366.1161397. URL https://doi.
  T., Hallacy, C., Turley, N., Deutsch, N., Goel, V., Ward,
                                                                      org/10.1145/1161366.1161397.
  J., Konstantinidis, A., Zaremba, W., Ouyang, L., Bogn-
  donoff, L., Gross, J., Medina, D., Yoo, S., Lee, T., Lowe,
                                                                    Ueoka, H., Murawaki, Y., and Kurohashi, S. Frustratingly
  R., Mossing, D., Huizinga, J., Jiang, R., Wainwright, C.,
                                                                      Easy Edit-based Linguistic Steganography with a Masked
  Almeida, D., Lin, S., Zhang, M., Xiao, K., Slama, K.,
                                                                      Language Model. In Proceedings of the 2021 Conference
  Bills, S., Gray, A., Leike, J., Pachocki, J., Tillet, P., Jain,
                                                                      of the North American Chapter of the Association for
  S., Brockman, G., and Ryder, N. ChatGPT: Optimizing
                                                                      Computational Linguistics: Human Language Technolo-
  Language Models for Dialogue, November 2022. URL
                                                                      gies, pp. 5486–5492, Online, June 2021. Association for
  https://openai.com/blog/chatgpt/.
                                                                      Computational Linguistics. doi: 10.18653/v1/2021.naacl-
Tan, R., Plummer, B., and Saenko, K. Detecting Cross-                 main.433. URL https://aclanthology.org/
  Modal Inconsistency to Defend Against Neural Fake                   2021.naacl-main.433.
  News. In Proceedings of the 2020 Conference on Empiri-
                                                                    Vaswani, A., Shazeer, N., Parmar, N., Uszkoreit, J., Jones,
  cal Methods in Natural Language Processing (EMNLP),
                                                                      L., Gomez, A. N., Kaiser, L., and Polosukhin, I. Attention
  pp. 2081–2106, Online, November 2020. Association
                                                                      Is All You Need. arXiv:1706.03762 [cs], December 2017.
  for Computational Linguistics. doi: 10.18653/v1/2020.
                                                                      URL http://arxiv.org/abs/1706.03762.
  emnlp-main.163. URL https://aclanthology.
  org/2020.emnlp-main.163.
                                                                    Venugopal, A., Uszkoreit, J., Talbot, D., Och, F., and
Tay, Y., Bahri, D., Zheng, C., Brunk, C., Metzler, D., and            Ganitkevitch, J. Watermarking the Outputs of Struc-
  Tomkins, A. Reverse Engineering Configurations of Neu-              tured Prediction with an application in Statistical Ma-
  ral Text Generation Models. In Proceedings of the 58th              chine Translation. In Proceedings of the 2011 Confer-
  Annual Meeting of the Association for Computational                 ence on Empirical Methods in Natural Language Pro-
  Linguistics, pp. 275–279, Online, July 2020. Association            cessing, pp. 1363–1372, Edinburgh, Scotland, UK., July
  for Computational Linguistics. doi: 10.18653/v1/2020.               2011. Association for Computational Linguistics. URL
  acl-main.25. URL https://aclanthology.org/                          https://aclanthology.org/D11-1126.
  2020.acl-main.25.
                                                                    Wilson, A., Blunsom, P., and Ker, A. D. Linguis-
Tay, Y., Dehghani, M., Tran, V. Q., Garcia, X., Bahri, D.,           tic steganography on Twitter: Hierarchical lan-
  Schuster, T., Zheng, H. S., Houlsby, N., and Metzler, D.           guage modeling with manual interaction. In Me-
  Unifying language learning paradigms. arXiv preprint               dia Watermarking, Security, and Forensics 2014,
  arXiv:2205.05131, 2022.                                            volume 9028, pp. 9–25. SPIE, February 2014.
                                                                     doi: 10.1117/12.2039213.    URL https://www.
Tian, E. Gptzero update v1, January 2023. URL https:                 spiedigitallibrary.org/conference-
  //gptzero.substack.com/p/gptzero-                                  proceedings-of-spie/9028/902803/
  update-v1.                                                         Linguistic-steganography-on-Twitter--
                                        A Watermark for Large Language Models.

  hierarchical-language-modeling-with-
  manual/10.1117/12.2039213.full.
Wolf, T., Debut, L., Sanh, V., Chaumond, J., Delangue,
 C., Moi, A., Cistac, P., Rault, T., Louf, R., Funtow-
 icz, M., Davison, J., Shleifer, S., von Platen, P., Ma,
 C., Jernite, Y., Plu, J., Xu, C., Scao, T. L., Gugger,
 S., Drame, M., Lhoest, Q., and Rush, A. M. Hugging-
 Face’s Transformers: State-of-the-art Natural Language
 Processing. arXiv:1910.03771 [cs], July 2020. URL
 http://arxiv.org/abs/1910.03771.
Wolff, M. and Wolff, S. Attacking Neural Text Detectors.
 arxiv:2002.11768[cs], January 2022. doi: 10.48550/
 arXiv.2002.11768. URL http://arxiv.org/abs/
 2002.11768.
Zellers, R., Holtzman, A., Rashkin, H., Bisk, Y., Farhadi,
  A., Roesner, F., and Choi, Y. Defending Against Neural
  Fake News. In Advances in Neural Information Pro-
  cessing Systems, volume 32. Curran Associates,
  Inc., 2019.         URL https://proceedings.
  neurips.cc/paper/2019/hash/
  3e9f0fc9b2f89e043bc6233994dfcf76-
  Abstract.html.

Zhang, S., Roller, S., Goyal, N., Artetxe, M., Chen, M.,
  Chen, S., Dewan, C., Diab, M., Li, X., Lin, X. V., Mi-
  haylov, T., Ott, M., Shleifer, S., Shuster, K., Simig, D.,
  Koura, P. S., Sridhar, A., Wang, T., and Zettlemoyer,
  L. Opt: Open pre-trained transformer language models,
  2022.

Zhu, J., Kaplan, R., Johnson, J., and Fei-Fei, L.
  HiDDeN: Hiding Data with Deep Networks.         In
  Proceedings of the European Conference on Computer
  Vision (ECCV), pp. 657–672, 2018. URL https:
  //openaccess.thecvf.com/content_ECCV_
  2018/html/Jiren_Zhu_HiDDeN_Hiding_
  Data_ECCV_2018_paper.html.
Ziegler, Z., Deng, Y., and Rush, A. Neural Linguistic
  Steganography. In Proceedings of the 2019 Conference
  on Empirical Methods in Natural Language Processing
  and the 9th International Joint Conference on Natural
  Language Processing (EMNLP-IJCNLP), pp. 1210–1215,
  Hong Kong, China, November 2019. Association for
  Computational Linguistics. doi: 10.18653/v1/D19-1115.
  URL https://aclanthology.org/D19-1115.
                                               A Watermark for Large Language Models. Appendix Page 1 of 9.

 idx    prompt                               real completion                      no watermark (NW)                  watermarked (W)                     S      (NW)    (W)     (NW)   (W)
                                                                                                                                                                z       z       PPL    PPL

 1011   [...]nned any special treatment      a habit that earned him the          he was nicknamed ”The Devil”),     another Stevens habit), Stevens     0.87   0.14    8.20    8.77   10.33
        as an officer. The living quarters   nickname ”Big Smoke”), he            Stevens was a man who could        impressed them so much
        reserved for him – palatial by       and politics didn’t mix well.        get anything done. He had          that he even earned the nick-
        camp standards – remained            Signing on in 1905 ”until            one major flaw: He was an          name ”Bully Stevens” from
        empty as he bunked nearer to         he could predict success or          expert at getting things done      a group of workers.\nAs the
        the workers. Straight-talking        failure according to his own         – without getting anything         tedious, years-long construction
        and cigar-chomping (                 judgment,” Stevens resigned in       done. The problem was, he got      dragged on – years and years
                                             19[...truncated]                     t[...truncated]                    a[...truncated]

 924    [...] Helen Cavallo.... She’s        Adventurers,” Courtney               Child,” Courtney Love, is one of   World: The Parental Roadmap         0.87   -0.28   9.62    6.95   10.30
        so funny and so warm, and            Watkins, hosts ”Thinking Up”         the series’ executive producers.   for Success,” Gilmore also
        she’s the kind of person the         – which provides imaginative         Gilmore said the Disney team       noted that there’s an oppor-
        kids won’t look away from,           children’s activities, drawing       has a ”talent for building         tunity to harness the power
        and the moms won’t look away         from her eclectic background as      relationships” with the target     of social media to share
        from.”\nTelevision personality       a teacher of kindergarten and art    audience, who, she said, are       stories and provide expert
        and author of ”Courtney’s            and a designer of je[...truncated]   ”very passionate [...truncated]    advice.\n”We’ve seen that, too,”
        Creative                                                                                                     she s[...truncated]

 1151   [...]Carrie and a formidable         forceful notes she sings with        confident, vampish Carrie          awful person inside that she        0.87   -0.99   8.77    8.40   12.33
        Heather Orth as her frighten-        dynamic conviction. Cohen’s          whose songwriting is in a          fights so hard to control with
        ingly religious mother.\nIt’s        book works best for those            state of constant revising. It’s   forced bravado.\nBut the
        not Oeschger’s fault that there’s    who know the story well -            a shame, because Oeschger          script’s missteps and musical
        a big disconnect between the         no small number - jumping            is an able actress. And a          shortcomings, especially in the
        painfully shy outsider she plays     from one plot point to the next      terrific singer.\nThe original     tightly-crafted scenes, leave the
        so convincingly and the              without connecting the dots.         production, which had just two     main characters far[...truncated]
                                             Ca[...truncated]                     a[...truncated]

 853    [...]? Transferring misbehaving      ry is the by-product of racism.      ry in schools is rampant and       ry against Orang Asli children is   0.87   0.99    10.47   7.42   10.55
        government servants will not         This is just another form of eth-    this is not acceptable. Muslims    a new low. They’re not children
        solve any problem. They must         nocentrism and xenophobia due        should not be allowed to           to be bullied or manipulated
        be suspended and demoted.            to BN’s 50 years of racially di-     enter the schools.\nTun: I am      by the teachers.\nHow come
        This is to ensure they will          vided political parties and racist   saddened and disappointed          the teachers are the only people
        think twice before doing             policies.\nIslam, Christianity       at how our education system        doing such acts? Why not the
        anything.\nAnonymous                 and other [...truncated]             is being used to promote           parents?\nI read o[...truncated]
        #18452573: Bigot                                                          discri[...truncated]

 341    [...]When more responsible           poll that this particular article    more time at the facts.\nThe       day at the number of school         0.88   -0.42   9.22    1.12   13.66
        people carry, violent crime goes     is using for it’s numbers.\nThe      “Fix Gun Checks Act” would         shootings that have occurred
        down. The FBI crime statistics       poll used 2 Senate Districts         make it tougher for the mentally   since Columbine. They were
        don’t lie. Why do the left and       in the State of VA. District 21      ill to legally buy guns by         not just random shootings. They
        gun grabbing crowd ignore this       and District 38.\nwith the total     strengthening background           were planned. In the preplanned
        fact? Liberalism is a mental         numbers of respondents being         checks so people like James        shootings, the students/victims
        disorder.\nLets look one             305 voters i[...truncated]           Holmes (the Aurora shooter)        were well trained a[...truncated]
                                                                                  can[...truncated]


                      Table 3. High spike entropy examples under a δ = 2.0, γ = 0.5 watermark with multinomial sampling.




A. Experimental Details
A.1. Sample Outputs
We provide series of representative outputs from different ranges in the sample space for model generations under a soft
watermark with parameters δ = 2.0, γ = 0.5 under the multinomial sampling scheme. To tabulate these outputs, the ∼ 500
generations collected at this setting are either sorted by the average spike entropy of the watermarked model’s output
distribution at generation time, or the measured test statistic, the z-score for that sequence. The top and bottom 5 samples
according to these orderings are shown for both entropy (Table 4 and Table 3) and z-score (Table 6 and Table 5).

A.2. Measuring Perplexity: Oracle Language Model
To compute perplexity, the larger, Oracle Language Model is fed the original prompt as input, as described in the main
body, and perplexity is computed via taking the exponential of the average token-wise loss according to the oracle’s next
token distribution at every output index. Note that loss is computed for only the generated tokens produced by either a
watermarked or non-watermarked model.

B. Detailed Threat Model
For completeness, we formally define the threat model for the attacks discussed in Section 7 here. As described, attacks may
occur when malicious users operate bots/sock-puppets on social media, try to fool a CATPCHA, or complete an academic
assignment (Foltýnek et al., 2019). In this work we formally define adversarial behavior as all efforts by a party the using
machine-generated text to remove the watermark. It is ultimately important to remember that we describe a watermark only
on the tokens of the generated text, i.e. on its form and style, and not on its semantic content. For example, a completely
                                             A Watermark for Large Language Models. Appendix Page 2 of 9.

 idx    prompt                              real completion                   no watermark (NW)                  watermarked (W)                    S      (NW)    (W)     (NW)   (W)
                                                                                                                                                           z       z       PPL    PPL

 132    [...]cond season at Hall Bros       we copped a few floggings with    we copped a few floggings with     we copped a few floggings with     0.58   -1.27   -1.13   1.05   1.04
        Oval.\nThe defender also            all those juniors blokes coming   all those juniors blokes coming    all those juniors blokes coming
        admitted his surprise at Young’s    in,” Galvin said.\n“Now, we’ve    in,” Galvin said.\n“Now, we’ve     in,” Galvin said.\n“Now, we’ve
        run to the finals but credited      kept that core group together     kept that core group together      kept that core group together
        the injection of youth into the     for two years and I think we’ve   for two years and I think we’ve    for two years and I think we’ve
        side.\n“We were really in a         come along quicker than we an-    come along quicker than we         come along quicker than we
        building phase last year and        ticipated.\nROCK[...truncated]    anticipated.\n“Tha[...truncated]   anticipated.\n“Tha[...truncated]

 850    [...]son tear through the           Village.\nCopper Ski Resort       Village.\nCopper Mountain          Village.\nA rider heads down       0.61   0.00    5.37    4.58   1.18
        banner Friday, Nov. 16, in          Chief Operations Officer Jesse    Resort will open Friday with       a slope on the opening day of
        Copper Mountain’s East Vil-         True high fives first chairlift   275 acres of skiable terrain       2018-2019 season at Copper
        lage.\nBetty the Yeti rallies       riders of the 2018-2019 ski       based out of East and West         Mountain.\nA rider heads
        the first chairlift riders of the   season Friday, Nov. 16, in        villages.\nThe ski area will       down a slope on the opening
        2018-2019 ski season Friday,        Copper Mountain’s East            open on a limited schedule on      day of 2018-2019 season at
        Nov. 16, in Copper Mountain’s       Village.\nCopper Mountain         Friday, Nov. 16, followed by a     Copper Mountain.\nA rider
        East                                reside[...truncated]              [...truncated]                     heads down[...truncated]

 939    [...]ngs.\nAnd now we have          version of The Daily Show         top comedy show after the          leading comedy show and radio      0.61   0.99    2.83    4.86   1.27
        Trump calling on Bee to be          because of the way its comedy     host criticized the military’s     host, Ahmed Mansour, from
        fired. You know who else            mocked the government. The        coup over a year ago. And          entering the country.\nTrump’s
        hates comedy at their expense?      show’s star, Bassem Youssef,      then President Vladimir Putin      attacks on freedom of expres-
        Authoritarian leaders. Egypt’s      had to flee the country and is    banned comedy on Russian           sion go far beyond just news
        President Abdel Fattah el-Sisi,     now living in exile with his      television over the same           media. Trump also wants
        a man Trump loves, banned           family.\nTurkey’s strongman       topic.\nIt’s not hard to see why   to silence those in the enter-
        Egypt’s                             [...truncated]                    Trum[...truncated]                 tai[...truncated]

 444    [...]1 on the season with a         stopped 18 of 19 shots in         stopped 28 of 30 shots in the      stopped 30 of 34 shots in the      0.62   -0.99   2.40    1.33   1.45
        2.76 GAA and.906 save               the Blue Jackets’ 2-0 loss        Blue Jackets’ 3-2 shootout loss    Blue Jackets’ 6-2 win over the
        percentage.\nMar. 11 5:28           to the Islanders on Monday.       to the Islanders on Sunday. The    Canadiens on Monday. The
        PM PT6:28 PM MT7:28                 The defeat dropped him to         loss dropped him to 30-22-1        victory pushed him to 31-21-1
        PM CT8:28 PM ET0:28                 29-22-1 on the season with        on the season with a 2.76 GAA      on the season with a 2.72 GAA
        GMT8:28 5:28 PM MST6:28             a 2.74 GAA and.907 save           and.906 save percentage.\nMar.     and.908 save percentage.\nMar.
        PM CST7:28 PM EST4:28               percentage.\nMar. 9 5:41 PM       10 6:15 PM PT7:15[...truncated]    10 11:49 AM PT12:49 PM
        UAE (+1)20:28 ET21:28 BRT -         PT6:41 PM MT7:[...truncated]                                         [...truncated]
        Sergei Bobrovsky

 1171   [...]South Elliott Place, near      .\n(718) 624-9267; 218 Court      .\n(718) 857-8863; 620             .\n\nBusiness in the               0.62   -0.71   11.17   1.09   1.48
        Lafayette Street, Fort Greene;      Street, near Warren Street,       Vanderbilt Avenue, Prospect        Park\n\nHaley’s,
        $; no smoking; Mastercard and       Cobble Hill; $; no smoking;       Heights; $$; no smoking;           77\n\nHaley’s Restau-
        Visa.\n(718) 857-8863; 620          American Express, Mastercard      American Express, Mastercard,      rant, 77\n\nHaley’s,
        Vanderbilt Avenue, Prospect         and Visa.\n(718) 499-5557;        Visa.\n(718) 857-8863; 620         77\n\nHaley’s,
        Heights; $$; no smoking;            426A Seventh Avenue, near         Vanderbilt Avenue, Prospect        77\n\nHaley’s,
        American Express, Mastercard,       15th Street, Park Slope; $; no    Heights; $$; no smoking;           77\n\nHaley’s,
        Visa                                smok[...truncated]                American Express[...truncated]     77\n\nHaley’s,
                                                                                                                 77\n\nHaley’s,
                                                                                                                 77\n\nHaley’s,
                                                                                                                 77\n\nHaley’s,
                                                                                                                 77\n\nHaley’s,
                                                                                                                 77\n\nHaley’s,
                                                                                                                 77\n\nHaley’s,[...truncated]


                      Table 4. Low spike entropy examples under a δ = 2.0, γ = 0.5 watermark with multinomial sampling.




new essay written based on an outline or initial draft provided by a LM could not be detected. Such semantic watermarks
may be possible, but we do not study this setting here.



Threat Model. We assume two parties, a model owner providing a text generation API, and an attacker attempting to
remove the watermark from the API output. The attacker moves second, and is aware that the API contains a watermark.
In public mode, the attacker is aware of all details of the hashing scheme and initial seed. In private mode, the attacker is
aware of the watermark implementation, e.g. Algorithm 3, but has no knowledge of the key of the pseudo-random function
F . The attacker attempts to reduce the number of green-listed occurrences in the text, reducing the z-score computed by a
defender. In public mode, any party can evaluate the watermark. In private mode, only the model owner can evaluate the
watermark and provides a text detection API. We assume that this API is rate-limited. We assume the attacker has access to
other non-watermarked language models, but these models are weaker than the API under attack. The attacker is allowed to
modify the generated text in any way.
Note that removing the watermark is always a trivial task if language model quality is disregarded – one can simply replace
the entire text with random characters. For this reason only attacks that result in a reasonable language quality trade-off for
the attacker are relevant. A defense is hence also successful if any watermark removal by the attacker reduces the quality of
generated text to that of generated text achievable using a public model.
                                               A Watermark for Large Language Models. Appendix Page 3 of 9.

 idx    prompt                                real completion                    no watermark (NW)                   watermarked (W)                     S      (NW)    (W)     (NW)   (W)
                                                                                                                                                                z       z       PPL    PPL

 1105   [...]ent to mark 80 important         tells the story behind one of      uses archive footage to ex-         explores Australia’s National       0.78   0.85    11.46   3.40   5.22
        moments in our shared history.        the greatest buildings of the      plore the history of the Opera      Art Gallery. It tells the history
        Looking back it’s easy to             twentieth century and explores     House. It’s the first and only      of the construction, and evo-
        see these moments changed             the cultural heritage that has     full-length documentary on          lution of a work that has been
        the way Australians lived             ensued for more than forty years   the Opera House, and the            called one of the most signifi-
        and thought.\nThe Opera               to the present day.\nA selection   production is helmed by 90s         cant cultural legacies of Aus-
        House Project is an online            of archival [...truncated]         documentary maker and broad-        tralian art.\nSydn[...truncated]
        documentary that                                                         cast[...truncated]

 354    [...]epeatedly to first see the       1/0 below (called a Boolean        the command ”tooltips 0” in the     the tooltip to the right of         0.71   -0.42   11.46   1.59   3.00
        group list, then the correct          value - [bool]), which indicates   Console.\n\nThere are a range       this group list.\n\nA list of
        usage of the commands.\nwill          that using 1 enables a function,   of useful commands which can        all commands can also be
        turn the Tool Tips on. Using          0 disables it. The use of #        be accessed through the game        displayed by pressing the
        the value 0 in front of the above     (or [float]) after a command       console, or entered into the.con    ˜key repeatedly, typing the
        command will turn the Tool            below means a numeric value is     files. To open the console, press   commands and then pressing
        Tips off. This is shown as            required for the [...truncated]    the tilde (˜) [...truncated]        the TAB key repeatedly,
                                                                                                                     again.\n\nA li[...truncated]

 808    [...]called it Kevin Hart Presents    his friend—you feel his joy and    in bed with him, and you’re         the luckiest man in the world.      0.81   3.68    11.74   3.75   5.17
        Chris Rock’s “Top Five With           his pain. If he has asthma, you    ready to go to sleep. I met         And then just like that, Kevin
        Kevin Hart.” Hillary should           have asthma. That’s because        Kevin the night before the          Hart makes you feel like a
        announce Kevin as her run-            Kevin’s vulnerable. When he’s      show, and he came up to my          complete moron.\nI just
        ning mate and be done with            talking about his kids, his kids   dressing room and hugged            finished playing an iPhone
        it.\nAfter he makes you laugh         know more than him. He’s not       me and said, “This is the best      game called You’re the Best
        for an hour, you feel like you’re     afraid to be “f[...truncated]      show of the year.” He was just      Dad Ever, and I was trying to
                                                                                 li[...truncated]                    gi[...truncated]

 438    [...] logged into their Google        Analytics accounts for each        Analytics data to calculate         + accounts to see different num-    0.77   1.41    11.88   9.24   4.10
        account and have verified             individual web site you manage.    ranking sentiment.\nGoogle          bers.\nGoogle also released
        profiles that match queries           The topic came up before, as       have a new feature called           their own great blog post on the
        for the site.\nGoogle’s John          long as you are not spamming       Keyword Difficulty Analysis         news algorithm. They give lots
        Mueller said there is no ranking      Google - there also is no down     that shows you the keywords         of great advice to help your site
        benefit in using different Google     side to using the same accounts    your competitors are ranking for.   do better.\nFinally, at the end
        Search Console and Google             across multiple we[...truncated]   It shows the demand curve as        of September [...truncated]
                                                                                 [...truncated]

 315    [...]tled out of court and publicly   returned with some moderate        continued to tour, and Barry        ’ 1990 album, “Spirits of           0.68   2.97    12.73   3.15   1.93
        reconciled.\nIn the ’80s the          hits in the late 1990s and were    became a television pro-            the Century,” was a mixed
        band’s popularity waned in            inducted into the Rock and Roll    ducer.\nBut in the early ’90s,      critical and commercial suc-
        the United States but remained        Hall of Fame in 1997. With         the Bee Gees’ popularity re-        cess.\nWhen the brothers
        strong abroad. Robin released         his brothers, Mr. Gibb won         mained high. They scored a hit      were nominated for a Grammy
        three solo albums, with limited       six Grammys.\nIn addition          with “Don’t Stop Believing”         Award in 1990, Mr. Gibb’s
        success. The Bee Gees                 to his wife and his brother        in 1990, and in 1992 the Bee        “You Should Be Dancing” and
                                              [...truncated]                     Ge[...truncated]                    “Massachusetts,[...truncated]


                           Table 5. High z-score examples under a δ = 2.0, γ = 0.5 watermark with multinomial sampling.



C. Detection Accuracy of Multinomial Sampling
When a multinomial sampler is used (which is assumed by Theorem 4.2), we use the softmax output with standard
temperature hyperparameter temp=0.7. We analyze the alignment between the empirical strength of the watermark and
the theoretical lower bound for γ = .5 in Figure 7. We find that the theoretical bound is quite tight for smaller values of δ,
but the theorem under-estimates watermark sensitivity for larger δ.
ROC curves for multinomial sampling, and greedy decoding with 8-way beam search in the 200 token case are depicted in
Figure 8 and Figure 9 (Subsets of Figure 4 from the main work.). Tables with error rates and accuracy numbers at selected z
values are provided in Table 2.

D. Minor Variations
Multiple Watermarks. A company might also apply multiple watermarks to generated text, taking the union of all red
lists at each token. This is a compromise in terms of watermark effectiveness, compared to a single watermark, however it
allows additional flexibility. A company could run a public/private watermarking scheme, giving the public access to one of
the watermarks to provide transparency and independent verification that text was machine-generated. At the same time, the
company can keep the second watermark private and test text against both watermarks, to verify cases reported by the public
watermark, or again to provide a stronger detection API. Such a setup would be especially effective in detecting whether an
attack took place that attempted to remove the public watermark.

Selective Watermarks in response to malicious activity Watermarks could also be used selectively. An API owner could
turn on watermarking (or dial up its strength considerably via increased δ) only when faced with suspicious API usage by
some accounts, for example if a request appears to be part of malicious activity like creating synthetic tweets. This would
                                           A Watermark for Large Language Models. Appendix Page 4 of 9.

 idx   prompt                             real completion                   no watermark (NW)                   watermarked (W)                     S      (NW)    (W)     (NW)   (W)
                                                                                                                                                           z       z       PPL    PPL

 132   [...]cond season at Hall Bros      we copped a few floggings with    we copped a few floggings with      we copped a few floggings with      0.58   -1.27   -1.13   1.05   1.04
       Oval.\nThe defender also           all those juniors blokes coming   all those juniors blokes coming     all those juniors blokes coming
       admitted his surprise at Young’s   in,” Galvin said.\n“Now, we’ve    in,” Galvin said.\n“Now, we’ve      in,” Galvin said.\n“Now, we’ve
       run to the finals but credited     kept that core group together     kept that core group together       kept that core group together
       the injection of youth into the    for two years and I think we’ve   for two years and I think we’ve     for two years and I think we’ve
       side.\n“We were really in a        come along quicker than we an-    come along quicker than we          come along quicker than we
       building phase last year and       ticipated.\nROCK[...truncated]    anticipated.\n“Tha[...truncated]    anticipated.\n“Tha[...truncated]

 444   [...]1 on the season with a        stopped 18 of 19 shots in         stopped 28 of 30 shots in the       stopped 30 of 34 shots in the       0.62   -0.99   2.40    1.33   1.45
       2.76 GAA and.906 save              the Blue Jackets’ 2-0 loss        Blue Jackets’ 3-2 shootout loss     Blue Jackets’ 6-2 win over the
       percentage.\nMar. 11 5:28          to the Islanders on Monday.       to the Islanders on Sunday. The     Canadiens on Monday. The
       PM PT6:28 PM MT7:28                The defeat dropped him to         loss dropped him to 30-22-1         victory pushed him to 31-21-1
       PM CT8:28 PM ET0:28                29-22-1 on the season with        on the season with a 2.76 GAA       on the season with a 2.72 GAA
       GMT8:28 5:28 PM MST6:28            a 2.74 GAA and.907 save           and.906 save percentage.\nMar.      and.908 save percentage.\nMar.
       PM CST7:28 PM EST4:28              percentage.\nMar. 9 5:41 PM       10 6:15 PM PT7:15[...truncated]     10 11:49 AM PT12:49 PM
       UAE (+1)20:28 ET21:28 BRT -        PT6:41 PM MT7:[...truncated]                                          [...truncated]
       Sergei Bobrovsky

 302   [...] rating. The price target     LP (NASDAQ: LMRK) with            L.P. (NASDAQ: LMRK) with            , L.P. (NASDAQ: LMRK)               0.66   -2.55   2.83    1.75   2.08
       for Sol Gel Technologies is set    a Market Perform rating. The      an Overweight rating. The           with an Overweight rating.
       to $20. Sol Gel Technologies       price target for Landmark         price target for Landmark           Landmark Infrastructure
       shares closed at $11.13 on         Infrastructure Partners is        Infrastructure Partners is set to   Partners shares rose 7.39
       Friday.\nAnalysts at Wells         set to $18.50. Landmark           $12. Landmark Infrastructure        percent to close at $22.75 on
       Fargo initiated coverage on        Infrastructure Partners closed    Partners shares closed at           Friday.\nWells Fargo initiated
       Landmark Infrastructure            at $17.75 on Friday.\nBarclays    $10.02 on Friday.\nAnalysts at      coverage on Freshpet Inc.
       Partners                           initiated[...truncated]           Jef[...truncated]                   (NASDAQ: FRPT) [...truncated]

 482   [...]nika Aigner, with sister      itzerland’s Theo Gmur, Para-      eden’s Chris Vos won gold           eden’s Chris Vos clinched gold      0.70   -0.71   2.83    2.86   3.34
       Elisabeth as her guide, sprang     lympic champion in the men’s      in the men’s super-G at the         as the World Para Snowboard
       a surprise in women’s visually     standing giant slalom, suc-       World Para Snowboard World          World Cup Finals in Klövsjö
       impaired event on the fourth day   ceeded at the third attempt in    Cup Finals in Klövsjö in          concluded on Friday with
       of the World Para Alpine Skiing    beating France’s 18-year-old      Sweden.\nThe final day of           the main event for men’s and
       World Cup at the Spanish resort    world champion Arthur Bauchet     action in Klövsjö concludes       women’s single and double
       of La Molina.\nSw                  at the World Para Alpine          today with the men’s super-G        slalom.\nKlövsjö is set to host
                                          Ski[...truncated]                 and women’s [...truncated]          th[...truncated]

 939   [...]ngs.\nAnd now we have         version of The Daily Show         top comedy show after the           leading comedy show and radio       0.61   0.99    2.83    4.86   1.27
       Trump calling on Bee to be         because of the way its comedy     host criticized the military’s      host, Ahmed Mansour, from
       fired. You know who else           mocked the government. The        coup over a year ago. And           entering the country.\nTrump’s
       hates comedy at their expense?     show’s star, Bassem Youssef,      then President Vladimir Putin       attacks on freedom of expres-
       Authoritarian leaders. Egypt’s     had to flee the country and is    banned comedy on Russian            sion go far beyond just news
       President Abdel Fattah el-Sisi,    now living in exile with his      television over the same            media. Trump also wants
       a man Trump loves, banned          family.\nTurkey’s strongman       topic.\nIt’s not hard to see why    to silence those in the enter-
       Egypt’s                            [...truncated]                    Trum[...truncated]                  tai[...truncated]


                         Table 6. Low z-score examples under a δ = 2.0, γ = 0.5 watermark with multinomial sampling.

                                                                                Text is watermarked, i.e. machine-generated
                                          TP - Watermarked text is correctly flagged.                              FP - Text that is not watermarked is flagged.
Hypothesis Test is Rejected
                                          FN - Text is watermarked, but cannot be detected.                        TN - Text is not watermarked and is not flaggged.

Table 7. Reference table for possible outcomes of the hypothesis test. Type-I errors, false positives, are improbable by construction of
the watermarking approach, but type-II errors, false negatives, appear naturally for low-entropy sequences that cannot be watermarked.


give more leeway to benign API usages, but allow for improved tracing of malicious API utilization.

Discovering A Watermarking Scheme So far we assumed that an attacker is aware that a watermark is present. Could the
attack discover this fact only by analyzing generated text? For a hard watermark, this would be easy: Some combinations of
tokens will never be generated by the model, no matter how strongly they are prompted. Yet, for a soft watermark (especially
with small δ), that depends on, e.g. h = 10 tokens via Algorithm 3, this becomes harder. The attacker would need to
distinguish the modification of green list logits via δ from naturally occurring biases of the LM.

E. Proof of Theorem 4.2
We begin our proof with a useful lemma. Using the spike entropy, we can predict how often a watermarked language model
will spit out a green list token. When the entropy is high, the language model has a lot of freedom and we expect the model
to use green list tokens aggressively. When the entropy is low, the model is more constrained and it is more likely to use a
red list token.
Lemma E.1. Suppose a language model produces a raw (pre-watermark) probability vector p ∈ (0, 1)N . Randomly
partition p into a green list of size γN and a red list of size (1 − γ)N for some γ ∈ (0, 1). Form the corresponding
watermarked distribution by boosting the green list logits by δ, as in Equation (4). Define α = exp(δ).
                                 A Watermark for Large Language Models. Appendix Page 5 of 9.


                                                             1.0



                                                             0.9




                                    Fraction in Green List
                                                             0.8



                                                             0.7



                                                             0.6                                           Mean
                                                                                                           25th Percentile
                                                                                                           75th Percentile
                                                             0.5                                           Analytic Bound

                                                                   0        2          4            6       8          10
                                                                                      Green List Bias, δ



Figure 7. Empirical green list fraction vs bias parameter δ. We compare to the theoretical bound predicted by Theorem 4.2.
                                               w/attck w/attck                 w/attck w/attck
       sampling       ε count TPR@4.0 FNR@4.0 TPR@4.0 FNR@4.0 TPR@5.0 FNR@5.0 TPR@5.0 FNR@5.0
       m-nom.       0.1    487                     0.984               0.016      0.819           0.181     0.977            0.023   0.577   0.423
       m-nom.       0.3    487                     0.984               0.016      0.353           0.647     0.977            0.023   0.127   0.873
       m-nom.       0.5    487                     0.984               0.016      0.094           0.906     0.977            0.023   0.029   0.971
       m-nom.       0.7    487                     0.984               0.016      0.039           0.961     0.977            0.023   0.012   0.988
       beams        0.1    489                     0.998               0.002      0.834           0.166     0.998            0.002   0.751   0.249
       beams        0.3    489                     0.998               0.002      0.652           0.348     0.998            0.002   0.521   0.479
       beams        0.5    489                     0.998               0.002      0.464           0.536     0.998            0.002   0.299   0.701
       beams        0.7    489                     0.998               0.002      0.299           0.701     0.998            0.002   0.155   0.845

Table 8. Error rates for watermarked text before and after attack (w/attck) for generations of length T = 200 ± 5. For all settings we use
(δ, γ) = (2.0, 0.5). Results are shown for both multinomial sampling and greedy 8-way beam search. The TPR and FNR rates without
the attack are shown for reference, but they have no dependence on the attack budget ε. For all experiments, no false positives were
observed and so FPR= 0 and TPR= 1.


Sample a token index k from the watermarked distribution. The probability that the token is sampled from the green list is at
least                                                                               
                                                    γα             (1 − γ)(α − 1)
                                  P[k ∈ G] ≥                 S p,                      .
                                              1 + (α − 1)γ          1 + (α − 1)γ

Proof. When we add δ to the logits corresponding to the green list words, we increase their probabilities of being sampled.
We replace the raw probability pk for each green list word with the enlarged probability
                                                                                         αpk
                                                                        pw
                                                                         k ≜ P               P       ,
                                                                                  i∈R pi + α  i∈G pi

where G is the set of green list indices and R is the complementary set of red list indices. We denote the sizes of these sets
as NG and NR , respectively.
We begin our proof by bounding the size of a randomly chosen gre-list probability after it has been enlarged. Consider
the following process for creating the lists. First, choose a random entry pk and place it in the green list. Then, randomly
sample the remaining entries in the green list. The expected value of a randomly chosen probability from the green list can
be written
                                                                                             αpk
                                                                        E       E P              P       ,                                           (4)
                                                                       k<N G,R        i∈R pi + α  i∈G pi

where the inner expectation is over uniformly random green/red partitions that satisfy k ∈ G.
                                                A Watermark for Large Language Models. Appendix Page 6 of 9.



                        1.0                                                                               1.0



                        0.8                                                                               0.9




   True Positive Rate                                                                True Positive Rate
                        0.6                                                                               0.8
                                                                                                                            δ : 10.0, γ : 0.5, AUC:1.000, PPL:11.6
                                                                                                                            δ : 10.0, γ : 0.25, AUC:1.000, PPL:12.4
                                                                                                                            δ : 5.0, γ : 0.5, AUC:1.000, PPL:9.1
                        0.4                                                                               0.7               δ : 5.0, γ : 0.25, AUC:1.000, PPL:10.7
                                                                                                                            δ : 2.0, γ : 0.5, AUC:0.998, PPL:6.2
                                                                                                                            δ : 2.0, γ : 0.25, AUC:0.998, PPL:6.6
                        0.2                                                                               0.6               δ : 1.0, γ : 0.5, AUC:0.985, PPL:5.4
                                                                                                                            δ : 1.0, γ : 0.25, AUC:0.989, PPL:5.5
                                                                                                                            δ = 0, PPL: 5.1
                        0.0                                                                               0.5
                              0.0   0.2    0.4           0.6     0.8        1.0                                     10−2                    10−1                      100
                                          False Positive Rate                                                              False Positive Rate

                                                (a)                                                                              (b)

Figure 8. (a) ROC curve with AUC values for watermark detection. Curves for several choices of watermark parameters γ and δ
are shown - multinomial sampling is used across all settings. (b) The same chart, but with different axes to make detail visible. The
stronger watermarks corresponding to lower γ values and higher δ values achieve the best error characteristics.


Now let’s bound the inner expectation on the right. Consider the helper function
                                                                                        αpk
                                                                fk (p) = E P                P       ,
                                                                          G,R     i∈R i + α
                                                                                     p       i∈G pi

where G and R are sampled at random from the set of partitions that satisfy k ∈ G. The value of fk is invariant to
permutations in the order of the indices {pi , i ̸= k}. For this reason f (p) = EΠ f (Πp), where Π is a random permutation
that leaves pk in place. Also, fk is convex in p−k . By Jensen’s inequality,

                                                                   f (p) = E f (Πp) ≥ f (E Πp).
                                                                             Π                                  Π


The expectation on the right involves a probability vector p̄ ≜ EΠ Πp in which p̄i = (1 − p0 )/(N − 1) for i ̸= k. We now
have
                                                                    αpk
                    fk (p) ≥ fk (p̄) =                                                                                 (5)
                                       NR (1 − pk )/(N − 1) + α(NG − 1)(1 − p0 )/(N − 1) + αp0
                                                       αpk (N − 1)
                                     =                                                                                 (6)
                                       (NR + αNG − α)(1 − pk ) + αp0 (N − 1)
                                                       αpk (N − 1)
                                     =                                                                                 (7)
                                       NR + αNG − α + (αN − NR − αNG )pk
                                                        αN − α
                                     = pk                                                                              (8)
                                          NR + αNG − α + (αNR − NR )pk
                                                        αN
                                     ≥ pk                                .                                             (9)
                                          NR + αNG + (αNR − NR )pk
In the last step we used the fact that the numerator is larger than the denominator, and so adding α to the numerator and
denominator results in a small decrease in the bound. Also, note that the fraction on the right side of (9) is strictly greater
than 1 for any value of pk ∈ (0, 1) and α ≥ 1. For this reason the bound is never vacuous, as fk (p) > pk .
Now let γ = NG /N. This simplifies the notation of our intermediate result to
                                                                                     αpk
                                                            fk (p) ≥                                   .                                                                    (10)
                                                                       (1 − γ) + αγ + (α − 1)(1 − γ)pk
                                                  A Watermark for Large Language Models. Appendix Page 7 of 9.



                        1.0                                                                           1.0



                        0.8                                                                           0.9




   True Positive Rate                                                            True Positive Rate
                        0.6                                                                           0.8
                                                                                                                     δ : 10.0, γ : 0.5, AUC:1.000, PPL:1.2
                                                                                                                     δ : 10.0, γ : 0.25, AUC:1.000, PPL:1.2
                                                                                                                     δ : 5.0, γ : 0.5, AUC:1.000, PPL:1.2
                        0.4                                                                           0.7            δ : 5.0, γ : 0.25, AUC:1.000, PPL:1.3
                                                                                                                     δ : 2.0, γ : 0.5, AUC:0.999, PPL:1.2
                                                                                                                     δ : 2.0, γ : 0.25, AUC:1.000, PPL:1.3
                        0.2                                                                           0.6            δ : 1.0, γ : 0.5, AUC:0.987, PPL:1.2
                                                                                                                     δ : 1.0, γ : 0.25, AUC:0.977, PPL:1.2
                                                                                                                     δ = 0, PPL: 1.2
                        0.0                                                                           0.5
                              0.0   0.2     0.4           0.6    0.8    1.0                                 10−2                    10−1                      100
                                           False Positive Rate                                                     False Positive Rate

                                                 (a)                                                                     (b)

Figure 9. (a) ROC curve with AUC values for watermark detection. Curves for several choices of watermark parameter δ are shown -
greedy decoding and 8-way beam search is used to generate tokens in all settings. (b) The same chart, but with different axes to make
detail visible. Similarly to Figure 8, higher δ values achieve stronger performance, but additionally we see that for a given δ, the beam
search allows the watermark to capture slightly more AUC than the corresponding parameters under the multinomial sampling scheme.


Using this expression to simplify (4) we get
                                                                                   αN −1
                                                                                                                
                                                       αpk                                        (1 − γ)(α − 1)
                                      E   E P              P       = E fk (p) ≥              S p,                  .
                                    k<N G,R     i∈R pi + α  i∈G pi  k<N         1 + (α − 1)γ       1 + (α − 1)γ
The probability of sampling a token from the green list is exactly NG times larger than an average green list probability. The
probability of sampling from the green list is thus given by
                                                                                                   
                                             αpk                     γα             (1 − γ)(α − 1)
                     NG E E P                     P          ≥               S p,                     .
                          k<N G,R     i∈R pi + α     i∈G pi     1 + (α − 1)γ         1 + (α − 1)γ



It can be observed that the bound in Lemma E.1 is never vacuous; The probability of choosing a token from the green list is
trivially at least γ, and for any combination of finite logits the bound in Lemma E.1 is strictly greater than this trivial lower
bound. See the proof for a discussion of why.
Using this lemma, it’s now fairly straightforward to prove the main theorem.

Proof. Lemma E.1 bounds the probability of a single token being in the green list. To compute the total number of green list
tokens in the sequence, we simply sum this bound over all the tokens to get.
                                X        γα                       γα                   γαT
                       E |s|G =                   St = T E                 St ≥                 S⋆,
                                 t
                                    1 + (α  − 1)γ          t 1 + (α − 1)γ          1 + (α − 1)γ

where S (t) represents the entropy of the distribution of token t.
To get the variance bound, we begin by noting that the variance of a Bernoulli random variable with success probability p is
p(1 − p). The expected number of green list tokens is a sum of independent random Bernoulli variables, each representing
one token. These variables are not identically distributed, but rather each has a success probability given by Lemma E.1.
The variance of the sum is the sum of the variances, which is
                                γαS (t)              γαS (t)                 γαS (t)             γαS (t)
                        X                                                                                
            Var |s|G =                      1−                     =TE                    1−                  .
                         t
                            1 + (α − 1)γ         1 + (α − 1)γ           t 1 + (α − 1)γ        1 + (α − 1)γ
                                A Watermark for Large Language Models. Appendix Page 8 of 9.

The expectation on the right contains a concave function of S t . By Jensen’s inequality, we can pass the expectation inside
the function to get
                                                   γα Et S (t)           γα Et S (t)
                                                                                    
                                   Var |s|G ≤ T                    1−                   .
                                                 1 + (α − 1)γ          1 + (α − 1)γ
Finally, note that the probability of a token being in the green list is always at least γ, regardless of the distribution coming
from the language model. Lemma E.1 is never vacuous, and the success probability predicted by the Lemma is always at
least γ. If γ ≥ .5, then the variance of each Bernoulli trial is at most the variance of a Bernoulli trial with success probability
γ, which is given by γ(1 − γ). Plugging this into our bound gives

                                              γα Et S (t)          γα Et S (t)
                                                                              
                               Var |s|G ≤ T                   1−                 ≤ T γ(1 − γ).
                                            1 + (α − 1)γ         1 + (α − 1)γ



F. Proof of Proposition 4.3
Proof. The probability of sampling token k from the modified distribution is
                                                                     αpk
                                               p̂k = E P                 P      ,                                              (11)
                                                     G,R     i∈R p i + α i∈G pi

where G and R are random partitions of the vocabulary indices. We can write this expected value as the sum of a contribution
from the case in which k ∈ G, and one in which k ∈ R. We get
                                     αpk                               αpk
                      E P                P         =     E    P            P                                                   (12)
                     G,R     i∈R p i + α   i∈G p i   G,R,k∈G    i∈R pi + α i∈G pi
                                               αpk
                           +    E      P            P         ≤ γαpk + (1 − γ)pk = (1 + (α − 1)γ)pk .                          (13)
                                   ∈G
                             G,R,k /     i∈R i + α
                                             p         i∈G pi

The expected perplexity is then given by
                                X (t)       (t)
                                                  X     (t)   (t)
                             E      p̂k ln(pk ) =   E p̂k ln(pk ) ≤ (1 + (α − 1)γ)p∗ .
                               G,R                           G,R
                                     k                   k




Table 9. Performance measured using standard metrics Exact Match (EM) and whitespace-tokenized F1 score against each question’s
answer alias list. “(W)” indicates generation with the watermark. Data is 50,000 samples from the validation split of the unfiltered
version of TriviaQA dataset. Questions are posed to the model in a zero-shot manner with no in-context demonstrations. Prompt tem-
plate used: f"The following is a trivia question with a single correct factual answer. Please
provide the answer to the question.\n\nQuestion {q}\n\nAnswer: ". Generation is performed using greedy
decoding to maximize baseline/unwatermarked performance.
                        Model                        EM      EM (W)       F1     F1 (W)       z      z (W)
                        google/flan-ul2             0.374      0.336    0.415     0.378    -0.007    0.402
                        bigscience/bloomz           0.296      0.259    0.343     0.312     0.008    0.255



G. Impact of Watermarking on Model Factuality
A key benefit of the soft watermarking scheme is that it (passively) adapts to the current entropy in the model’s output
distribution. If the model is highly confident on its next few token predictions, say those representing a specific named entity,
then a soft watermark will not affect those predictions regardless of their factuality or groundedness. On the other hand, if
the model is not confident on any particular tokens, then under standard decoding schemes, whether or not the final decoded
output is hallucinatory will be a random event, and the watermark has an equal chance of upweighting tokens that result in
more factual or more hallucinatory utterances.
                              A Watermark for Large Language Models. Appendix Page 9 of 9.

To illustrate this, we present a small experiment that isolates this behavior. We take a model with reasonable competency in
knowledge-intensive, closed-book question answering and evaluate its performance on the validation set of the TriviaQA
question answering dataset (Joshi et al., 2017). Hypothesis: since answers to factoid questions should be short, low entropy
sequences, a soft watermark will yield low detection statistics, however, task performance will not degrade much under
application of the watermark. The results for this experiment are shown in Table 9 and provide some evidence that in
factuality critical generation scenarios, a softly watermarked model is unlikely to deviate that much from its unwatermarked
behavior (for better or worse). We observe less than a 4 point drop in Exact Match performance under the application
of a standard soft watermark (γ, δ = 0.5, 2.0) for both Google’s FLAN-UL2 model (Tay et al., 2022) and Huggingface
BigScience’s BLOOMZ model (Muennighoff et al., 2022).
However, we note that this particular experimental setup is not a situation where we would actually deploy the watermark or
expect it to work very well. Generating 5 to 10 tokens per question under greedy decoding and then testing those tokens
for exact correctness, is something of a worst-case estimate on the cost of watermarking. In this scenario the prompt is
highly constraining and the only things the watermark can do are either nothing, or directly cause the model to deviate from
the argmax. Such deviations would be detrimental on any question where the model “knows” the correct answer but isn’t
overwhelmingly confident in the token sequence required to represent it (especially the surface form). We leave a more
comprehensive study of the impacts of watermarking strategies on the factuality of LLMs in question answering and other
knowledge intensive settings to future research.
