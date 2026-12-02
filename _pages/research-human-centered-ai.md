---
title: "AI Centre@CSG - Human-Centered AI"
layout: textlay
excerpt: "Human-Centered AI research at the AI Centre"
sitemap: false
permalink: /research/human-centered-ai/
---

# Human-Centered AI

![A person exploring a visual chart that feeds back into a model]({{ site.baseurl }}/images/researchpic/tile-hcai.svg){: style="max-width: 560px; width: 100%;"}

AI models increasingly support decisions in science, industry, and transport. Their outputs are useful only when people can understand, check, and correct them. Our research in Human-Centered AI (HCAI) combines machine learning with interactive visual analytics, so that human knowledge and reasoning become part of model building, model explanation, and the analysis process itself. This work is done in collaboration with the [Fraunhofer Institute IAIS](https://www.iais.fraunhofer.de/) and the [Lamarr Institute for Machine Learning and Artificial Intelligence](https://lamarr-institute.org/).

One line of work concerns explainable AI (XAI). We review how human knowledge can be integrated into XAI methods [1] and argue for a shift from model-centric explanations towards explanations organised around the concepts and tasks of the human user [2]. We develop visual analytics techniques that put this into practice. Examples are interactive visual exploration of the logic of rule-based models [3] and a visual analytics approach to understanding compound potency prediction models in drug discovery [4].

A second line of work keeps the human in the loop of machine learning on complex data. RoSITa describes trajectory segments by shape signatures that do not change under rotation and scaling, and uses them for clustering and visual exploration [5]. Case studies with 2D and 3D movement data show that analysts can interpret the resulting groups and use them to produce labelled data for subsequent model training.

A third line of work studies how AI assistants can take part in the design of analytical workflows. We propose ATWL (Artifact–Transform Workflow Language), a formal language for representing, comparing, and reusing visual analytics workflows [6]. In a follow-up study, ATWL serves as a scaffold with which an AI assistant turns an analytical idea into a consistent workflow and a working prototype within an afternoon [7]. The case study and controlled experiments indicate that expert knowledge remains necessary for a good result, and that such scaffolds are most effective when applied after a first unconstrained design pass.

More details at [geoanalytics.net](https://www.geoanalytics.net).

### References

1. E. Cappuccio, B. Kathirgamanathan, S. Rinzivillo, G. Andrienko, N. Andrienko. Integrating human knowledge for explainable AI. *Machine Learning*, 2025, vol. 114, paper 250. DOI: [10.1007/s10994-025-06879-x](https://doi.org/10.1007/s10994-025-06879-x)
2. B. Kathirgamanathan, G. Andrienko, N. Andrienko. Going Beyond Model-Centric XAI towards Human-Centric Explanations. *EuroVis Workshop on Visual Analytics (EuroVA)*, 2026. Honorable Mention Award. DOI: [10.2312/eurova.20261012](https://doi.org/10.2312/eurova.20261012)
3. N. Andrienko, G. Andrienko, B. Kathirgamanathan. Interactive Visual Exploration of Rule-Based Model Logic. *IEEE Transactions on Visualization and Computer Graphics*, 2026, accepted. DOI: [10.1109/TVCG.2026.3689736](https://doi.org/10.1109/TVCG.2026.3689736)
4. B. Kathirgamanathan, T. Janela, E. Xerxa, G. Andrienko, J. Bajorath, N. Andrienko. From Prediction to Insight: Visual Analytics for Understanding Compound Potency Models. *IEEE Computer Graphics and Applications*, 2026, vol. 46, no. 3, pp. 133–140. DOI: [10.1109/MCG.2026.3675766](https://doi.org/10.1109/MCG.2026.3675766)
5. C. Landi, N. Andrienko, G. Andrienko, R. Guidotti. Advancing Rotation and Scale-Invariant Trajectory Representations for Maritime and Aviation Mobility Data Analysis. *Machine Learning*, 2026, vol. 115, no. 11, paper 255. DOI: [10.1007/s10994-026-07199-4](https://doi.org/10.1007/s10994-026-07199-4)
6. N. Andrienko, G. Andrienko, J. Bernard, M. Sedlmair. ATWL: A Formal Language for Representing, Comparing, and Reusing Visual Analytics Workflows. Under review in *IEEE Transactions on Visualization and Computer Graphics*. Preprint: arXiv:2605.25489, DOI: [10.48550/arXiv.2605.25489](https://doi.org/10.48550/arXiv.2605.25489), [geoanalytics.net/VAworkflows](https://geoanalytics.net/VAworkflows/)
7. G. Andrienko, N. Andrienko. From Idea to Prototype in an Afternoon: Scaffolded, AI-Assisted Rapid VA Prototyping. *IEEE Computer Graphics and Applications*, 2027, accepted. Preprint: arXiv:2606.31311, DOI: [10.48550/arXiv.2606.31311](https://doi.org/10.48550/arXiv.2606.31311), [geoanalytics.net/softsky](https://geoanalytics.net/softsky/)

[Back to the home page]({{ site.baseurl }}/) · [Our publications]({{ site.baseurl }}/publications)
