"""Plain-language descriptions derived only from recorded aggregate profiles."""


AXES = {
    "youth": ("social_media_hours", "age_years", "School-day social-media hours", "Mean respondent age"),
    "parent": ("total_screen_hours", "reported_child_age", "Estimated total-screen hours", "Mean reported child age"),
    "ukhls": ("ghq_caseness_score", "sf12_mental", "Mean GHQ caseness score", "Mean SF-12 mental score"),
    "memory": ("social_media_hours", "cognitive_reflection_crt_score", "Mean daily social-media hours", "Mean CRT score"),
    "interruption": ("pm_accuracy_delta", "pm_mean_rt_delta_seconds", "Mean PM accuracy change", "Mean PM response-time change (s)"),
}

FEATURE_LABELS = {
    "age_years": "Respondent age (years)",
    "social_media_hours": "School-day social-media hours (FL579) / daily hours (Mendeley)",
    "reported_child_age": "Reported child age (years)",
    "total_screen_hours": "Estimated total-screen hours (not social-media hours)",
    "loneliness_score": "Loneliness score",
    "ghq_caseness_score": "GHQ caseness score",
    "sf12_mental": "SF-12 mental score",
    "working_memory_rspan_score": "Reading Span proportion correct",
    "cognitive_reflection_crt_score": "CRT reflective-answer count",
    "ld_accuracy_delta": "Lexical Decision accuracy change (post − pre)",
    "ld_mean_rt_delta_seconds": "Lexical Decision response-time change (s)",
    "pm_accuracy_delta": "Prospective Memory accuracy change (post − pre)",
    "pm_mean_rt_delta_seconds": "Prospective Memory response-time change (s)",
}


def means(cluster):
    profile = cluster["profile"]
    return profile.get("means_original", {key: value for key, value in profile.items()
                                          if isinstance(value, (int, float)) and key != "share_pct"})


def _number(value, digits=2):
    return f"{float(value):.{digits}f}"


def describe(mart_key, cluster, all_clusters):
    """Return a descriptive title and text; no diagnosis or inferred effect."""
    values = means(cluster)
    cluster_id = cluster["id"]
    if mart_key == "youth":
        hours = values["social_media_hours"]
        peers = sorted(means(item)["social_media_hours"] for item in all_clusters)
        position = "Lower" if hours == peers[0] else "Highest" if hours == peers[-1] else "Middle"
        title = f"{position} reported social-media time"
        sentence = (f"Respondents average {_number(values['age_years'], 1)} years of age and "
                    f"{_number(hours)} hours of school-day social-media use.")
        categories = cluster["profile"].get("usage_categories", {})
        if categories:
            top_reason, share = max(categories.items(), key=lambda item: item[1])
            sentence += (f" The most common first stated reason is {top_reason.removeprefix('q6a_')} "
                         f"({_number(share * 100, 1)}%).")
        shares = cluster["profile"].get("top_outcome_shares", {})
        if shares:
            top, share = max(shares.items(), key=lambda item: item[1])
            sentence += f" The most common Q7 response is “{top}” ({_number(share * 100, 1)}% of this cluster)."
        return title, sentence
    if mart_key == "parent":
        categories = cluster["profile"].get("usage_categories", {})
        category = max(categories, key=categories.get) if categories else ""
        category_label = {"dx1_Yes_regularly": "Regular social-media use reported",
                          "dx1_Yes_occasionally": "Occasional social-media use reported",
                          "dx1_No": "No social-media use reported",
                          "dx1_Dont_know": "Parent unsure of social-media use"}.get(category)
        title = (f"{category_label} · {_number(values['total_screen_hours'])}h total screen"
                 if category_label else f"Mean {_number(values['total_screen_hours'])} hours of total screen time")
        sentence = (f"Parents report a child age averaging {_number(values['reported_child_age'], 1)} years. "
                    f"Estimated total screen time averages {_number(values['total_screen_hours'])} hours. "
                    "This time measure includes more than social media.")
        return title, sentence
    if mart_key == "ukhls":
        score = values["sf12_mental"]
        highest = max(means(item)["sf12_mental"] for item in all_clusters)
        title = "Higher SF-12 mental score" if score == highest else "Lower SF-12 mental score"
        sentence = (f"Mean loneliness is {_number(values['loneliness_score'])}, GHQ caseness "
                    f"{_number(values['ghq_caseness_score'])}, and SF-12 mental score {_number(score)}. "
                    "These are survey scores, not clinical diagnoses.")
        return title, sentence
    if mart_key == "memory":
        crt = values["cognitive_reflection_crt_score"]
        highest = max(means(item)["cognitive_reflection_crt_score"] for item in all_clusters)
        title = "Higher CRT score" if crt == highest else "Lower CRT score"
        sentence = (f"Training respondents average {_number(values['social_media_hours'])} reported daily "
                    f"social-media hours, {_number(values['working_memory_rspan_score'], 3)} Reading Span "
                    f"proportion correct, and {_number(crt)} CRT reflective answers. "
                    "The small held-out sample did not support stable clusters.")
        return title, sentence
    if mart_key == "interruption":
        delta = values["pm_accuracy_delta"]
        title = "Positive mean PM accuracy change" if delta >= 0 else "Negative mean PM accuracy change"
        sentence = (f"On the training split, mean Prospective Memory accuracy changed by "
                    f"{_number(delta, 3)} (post − pre), and mean response time changed by "
                    f"{_number(values['pm_mean_rt_delta_seconds'], 3)} seconds. "
                    "The held-out sample collapsed to one cluster.")
        return title, sentence
    return f"Cluster {cluster_id}", "Aggregate profile from the selected model run."
