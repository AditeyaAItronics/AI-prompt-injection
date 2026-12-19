from training.tune_thresholds import choose_thresholds


def test_well_separated_scores_give_a_narrow_band():
    scores = [0.01] * 50 + [0.05] * 50 + [0.95] * 50 + [0.99] * 50
    labels = [0] * 100 + [1] * 100
    low, high = choose_thresholds(scores, labels)
    assert low <= high
    assert high >= 0.05          # no clean sample is auto-blocked
    assert low <= 0.95           # no injection is auto-passed


def test_overlap_sends_the_mixed_region_to_the_judge():
    # injections at 0.5 score lower than some clean samples at 0.6
    scores = [0.1] * 40 + [0.6] * 20 + [0.5] * 20 + [0.95] * 40
    labels = [0] * 40 + [0] * 20 + [1] * 20 + [1] * 40
    low, high = choose_thresholds(scores, labels)
    assert low <= 0.5            # injections at 0.5 are not auto-passed
    assert high >= 0.6           # clean samples at 0.6 are not auto-blocked
    assert low <= high


def test_perfectly_separated_data_keeps_the_default_band():
    # In-distribution validation data with no overlap must not shrink the judge band to a point.
    scores = [0.001] * 100 + [0.0024] * 2 + [0.999] * 100
    labels = [0] * 100 + [1] * 2 + [1] * 100
    assert choose_thresholds(scores, labels) == (0.2, 0.9)


def test_band_can_only_widen():
    scores = [0.1] * 40 + [0.6] * 20 + [0.05] * 20 + [0.95] * 40
    labels = [0] * 40 + [0] * 20 + [1] * 20 + [1] * 40
    low, high = choose_thresholds(scores, labels, max_low=0.2, min_high=0.9)
    assert low <= 0.05 and high >= 0.9
