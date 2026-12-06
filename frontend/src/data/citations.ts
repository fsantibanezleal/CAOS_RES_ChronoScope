// The citation library (ADR-0016 §7 / ADR-0017 §4). Every entry carries a real DOI or URL; inline <Cite>
// and per-section <Refs> resolve against these ids. Transcribed from docs/research (the persisted, verified
// reference library). NEVER a bare author-year without a link, NEVER a bottom-of-page bibliography dump.
import type { Citation } from '@fasl-work/caos-app-shell';

export const CITATIONS: Citation[] = [
  { id: 'matrix-profile', label: 'Yeh et al. 2016', citation: 'Yeh et al. Matrix Profile I: All Pairs Similarity Joins for Time Series. ICDM 2016.', doi: '10.1109/ICDM.2016.0179' },
  { id: 'fluss', label: 'Gharghabi et al. 2017', citation: 'Gharghabi et al. Matrix Profile VIII: Domain Agnostic Online Semantic Segmentation at Superhuman Performance Levels. ICDM 2017.', doi: '10.1109/ICDM.2017.21' },
  { id: 'multiscale-entropy', label: 'Costa et al. 2002', citation: 'Costa, Goldberger and Peng. Multiscale Entropy Analysis of Complex Physiologic Time Series. Physical Review Letters 89, 068102.', doi: '10.1103/PhysRevLett.89.068102' },
  { id: 'lempel-ziv', label: 'Lempel and Ziv 1976', citation: 'Lempel and Ziv. On the Complexity of Finite Sequences. IEEE Transactions on Information Theory 22(1), 75-81.', doi: '10.1109/TIT.1976.1055501' },
  { id: 'fresh-filtering', label: 'Dependent-test feature filtering', citation: 'tsfresh documentation: feature significance testing and Benjamini-Yekutieli filtering under dependent hypotheses.', url: 'https://tsfresh.readthedocs.io/en/v0.21.0/text/feature_filtering.html' },
  { id: 'm4-daily', label: 'Monash M4 Daily corpus', citation: 'Godahewa et al. M4 Daily Dataset: 4,227 daily series, Monash Forecasting Repository, CC BY 4.0.', doi: '10.5281/zenodo.4656548' },
  { id: 'streaming-study', label: 'Adaptive interval replay study', citation: 'Santibáñez-Leal, F. (2026). Prequential Evaluation of Adaptive Prediction Intervals: A Fifteen-Series Replay Study. Preprint v2.6. Not peer reviewed.', doi: '10.5281/zenodo.24123073' },
  { id: 'chronoscope-report', label: 'ChronoScope technical report', citation: 'Santibáñez-Leal, F. (2026). ChronoScope: Time-Series Diagnostics, Forecast Evaluation and Numerical Provenance. Technical report v0.27.002. Not peer reviewed.', doi: '10.5281/zenodo.24891064' },
  { id: 'context-memory', label: 'Temporally validated forecast combinations', citation: 'Santibáñez-Leal, F. (2026). Temporally Validated Forecast Combinations on Two Benchmark Collections. Preprint v0.4. Not peer reviewed.', doi: '10.5281/zenodo.24891130' },
  { id: 'statsforecast', label: 'Nixtla StatsForecast', citation: 'Nixtla. StatsForecast model reference: AutoARIMA, AutoETS and AutoTheta.', url: 'https://nixtlaverse.nixtla.io/statsforecast/src/core/models.html' },
  { id: 'm4-weekly', label: 'Monash M4 Weekly', citation: 'Godahewa, R., et al. M4 Weekly Dataset, version 3. Monash Forecasting Repository. CC BY 4.0.', doi: '10.5281/zenodo.4656522' },
  { id: 'm3-monthly', label: 'Monash M3 Monthly', citation: 'Godahewa, R., et al. M3 Monthly Dataset, version 3. Monash Forecasting Repository. CC BY 4.0.', doi: '10.5281/zenodo.4656298' },
  { id: 'fforma', label: 'Montero-Manso et al. 2020', citation: 'Montero-Manso, P., Athanasopoulos, G., Hyndman, R. J., and Talagala, T. S. (2020). FFORMA: Feature-based Forecast Model Averaging. International Journal of Forecasting, 36(1), 86-92.', doi: '10.1016/j.ijforecast.2019.02.011' },
  { id: 'ade', label: 'Cerqueira et al. 2019', citation: 'Cerqueira, V., Torgo, L., Pinto, F., and Soares, C. (2019). Arbitrage of forecasting experts. Machine Learning, 108, 913-944.', doi: '10.1007/s10994-018-05774-y' },
  // --- scoring / classical ---
  { id: 'mase', label: 'Hyndman & Koehler 2006', citation: 'Hyndman, R. J., & Koehler, A. B. (2006). Another look at measures of forecast accuracy. International Journal of Forecasting, 22(4), 679-688.', doi: '10.1016/j.ijforecast.2006.03.001' },
  { id: 'msis', label: 'Gneiting & Raftery 2007', citation: 'Gneiting, T., & Raftery, A. E. (2007). Strictly Proper Scoring Rules, Prediction, and Estimation. Journal of the American Statistical Association, 102(477), 359-378.', doi: '10.1198/016214506000001437' },
  { id: 'theta', label: 'Assimakopoulos & Nikolopoulos 2000', citation: 'Assimakopoulos, V., & Nikolopoulos, K. (2000). The theta model: a decomposition approach to forecasting. International Journal of Forecasting, 16(4), 521-530.', doi: '10.1016/S0169-2070(00)00066-2' },
  { id: 'theta-ses', label: 'Hyndman & Billah 2003', citation: 'Hyndman, R. J., & Billah, B. (2003). Unmasking the Theta method. International Journal of Forecasting, 19(2), 287-290.', doi: '10.1016/S0169-2070(01)00143-1' },
  { id: 'hyndman-fpp', label: 'Hyndman & Athanasopoulos 2021', citation: 'Hyndman, R. J., & Athanasopoulos, G. (2021). Forecasting: Principles and Practice (3rd ed.). OTexts.', url: 'https://otexts.com/fpp3/' },
  { id: 'lightgbm', label: 'Ke et al. 2017', citation: 'Ke, G., et al. (2017). LightGBM: A Highly Efficient Gradient Boosting Decision Tree. NeurIPS 30.', url: 'https://papers.nips.cc/paper/6907-lightgbm-a-highly-efficient-gradient-boosting-decision-tree' },
  { id: 'm5', label: 'Makridakis et al. 2022 (M5)', citation: 'Makridakis, S., Spiliotis, E., & Assimakopoulos, V. (2022). The M5 competition: Background, organization, and implementation. International Journal of Forecasting, 38(4), 1325-1336.', doi: '10.1016/j.ijforecast.2021.07.007' },

  // --- transformers (LTSF lineage) + the linear debate ---
  { id: 'informer', label: 'Zhou et al. 2021 (Informer)', citation: 'Zhou, H., et al. (2021). Informer: Beyond Efficient Transformer for Long Sequence Time-Series Forecasting. AAAI-21.', url: 'https://arxiv.org/abs/2012.07436' },
  { id: 'autoformer', label: 'Wu et al. 2021 (Autoformer)', citation: 'Wu, H., et al. (2021). Autoformer: Decomposition Transformers with Auto-Correlation for Long-Term Series Forecasting. NeurIPS 34.', url: 'https://arxiv.org/abs/2106.13008' },
  { id: 'patchtst', label: 'Nie et al. 2023 (PatchTST)', citation: 'Nie, Y., et al. (2023). A Time Series is Worth 64 Words: Long-term Forecasting with Transformers. ICLR-23.', url: 'https://arxiv.org/abs/2211.14730' },
  { id: 'itransformer', label: 'Liu et al. 2024 (iTransformer)', citation: 'Liu, Y., et al. (2024). iTransformer: Inverted Transformers Are Effective for Time Series Forecasting. ICLR-24.', url: 'https://arxiv.org/abs/2310.06625' },
  { id: 'dlinear', label: 'Zeng et al. 2023 (DLinear/NLinear)', citation: 'Zeng, A., et al. (2023). Are Transformers Effective for Time Series Forecasting? AAAI-23.', url: 'https://arxiv.org/abs/2205.13504' },
  { id: 'nhits', label: 'Challu et al. 2023 (NHITS)', citation: 'Challu, C., Olivares, K.G., Oreshkin, B.N., et al. (2023). NHITS: Neural Hierarchical Interpolation for Time Series Forecasting. AAAI-23.', url: 'https://arxiv.org/abs/2201.12886' },
  { id: 'tft', label: 'Lim et al. 2021 (TFT)', citation: 'Lim, B., et al. (2021). Temporal Fusion Transformers for interpretable multi-horizon time series forecasting. International Journal of Forecasting, 37(4), 1748-1764.', doi: '10.1016/j.ijforecast.2021.03.012' },

  // --- foundation models ---
  { id: 'fm-survey', label: 'Kottapalli et al. 2025 (FM survey)', citation: 'Kottapalli, S. R. K., et al. (2025). Foundation Models for Time Series: A Survey. arXiv:2504.04011.', url: 'https://arxiv.org/abs/2504.04011' },
  { id: 'chronos', label: 'Ansari et al. 2024 (Chronos)', citation: 'Ansari, A. F., et al. (2024). Chronos: Learning the Language of Time Series. arXiv:2403.07815.', url: 'https://arxiv.org/abs/2403.07815' },
  { id: 'chronos2', label: 'Amazon 2025 (Chronos-2)', citation: 'Amazon Science (2025). Chronos-2: universal, covariate-aware zero-shot forecasting. arXiv:2510.15821.', url: 'https://arxiv.org/abs/2510.15821' },
  { id: 'timesfm', label: 'Das et al. 2024 (TimesFM)', citation: 'Das, A., et al. (2024). A decoder-only foundation model for time-series forecasting. ICML-24. arXiv:2310.10688.', url: 'https://arxiv.org/abs/2310.10688' },
  { id: 'moirai', label: 'Woo et al. 2024 (Moirai)', citation: 'Woo, G., et al. (2024). Unified Training of Universal Time Series Forecasting Transformers. arXiv:2402.02592.', url: 'https://arxiv.org/abs/2402.02592' },
  { id: 'tirex', label: 'Auer et al. 2025 (TiRex)', citation: 'Auer, A., et al. (2025). TiRex: Zero-Shot Forecasting Across Long and Short Horizons. arXiv:2505.23719.', url: 'https://arxiv.org/abs/2505.23719' },
  { id: 'tirex2', label: 'Podest et al. 2026 (TiRex-2)', citation: 'Podest, P., et al. (2026). TiRex-2: Generalizing TiRex to Multivariate Data and Streaming. arXiv:2607.01204.', url: 'https://arxiv.org/abs/2607.01204' },
  { id: 'flowstate', label: 'IBM 2025 (FlowState)', citation: 'IBM Research (2025). FlowState: Sampling Rate Invariant Time Series Forecasting. arXiv:2508.05287.', url: 'https://arxiv.org/abs/2508.05287' },
  { id: 'ttm', label: 'Ekambaram et al. 2024 (Granite TTM)', citation: 'Ekambaram, V., et al. (2024). Tiny Time Mixers (TTM): Fast Pre-trained Models for Enhanced Zero/Few-Shot Forecasting. arXiv:2401.03955.', url: 'https://arxiv.org/abs/2401.03955' },

  // --- benchmarks + evaluation ---
  { id: 'gifteval', label: 'Aksu et al. 2024 (GIFT-Eval)', citation: 'Aksu, T., et al. (2024). GIFT-Eval: A Benchmark for General Time Series Forecasting Model Evaluation. arXiv:2410.10393.', url: 'https://arxiv.org/abs/2410.10393' },
  { id: 'fevbench', label: 'AutoGluon 2025 (fev-bench)', citation: 'Shchur, O., et al. (2025). fev-bench: A Realistic Benchmark for Time Series Forecasting. arXiv:2509.26468.', url: 'https://arxiv.org/abs/2509.26468' },
  { id: 'tfb', label: 'Qiu et al. 2024 (TFB)', citation: 'Qiu, X., et al. (2024). TFB: Towards Comprehensive and Fair Benchmarking of Time Series Forecasting Methods. PVLDB 17. arXiv:2403.20150.', url: 'https://arxiv.org/abs/2403.20150' },
  { id: 'prequential', label: 'Dawid 1984', citation: 'Dawid, A. P. (1984). Present Position and Potential Developments: Some Personal Views. Journal of the Royal Statistical Society A, 147(2), 278-292.', doi: '10.2307/2981683' },
  // the generator processes (Experiments: the scenario equations)
  { id: 'garch', label: 'Bollerslev 1986 (GARCH)', citation: 'Bollerslev, T. (1986). Generalized autoregressive conditional heteroskedasticity. Journal of Econometrics, 31(3), 307-327.', doi: '10.1016/0304-4076(86)90063-1' },
  { id: 'mackey-glass', label: 'Mackey & Glass 1977', citation: 'Mackey, M. C., & Glass, L. (1977). Oscillation and chaos in physiological control systems. Science, 197(4300), 287-289.', doi: '10.1126/science.267326' },
  { id: 'granger-joyeux', label: 'Granger & Joyeux 1980', citation: 'Granger, C. W. J., & Joyeux, R. (1980). An introduction to long-memory time series models and fractional differencing. Journal of Time Series Analysis, 1(1), 15-29.', doi: '10.1111/j.1467-9892.1980.tb00297.x' },
  { id: 'hosking', label: 'Hosking 1981', citation: 'Hosking, J. R. M. (1981). Fractional differencing. Biometrika, 68(1), 165-176.', doi: '10.1093/biomet/68.1.165' },

  // --- data ---
  { id: 'uci-electricity', label: 'Trindade 2015 (UCI Electricity)', citation: 'Trindade, A. (2015). ElectricityLoadDiagrams20112014. UCI Machine Learning Repository (CC BY 4.0).', doi: '10.24432/C58C86' },
];
