"""Reviewed mart contracts. Definitions trace to the Gold views and age catalog."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Mart:
    key: str
    title: str
    view: str
    database: str
    question: str
    source: str
    population: str
    age: str
    grain: str
    measures: tuple[str, ...]
    limitations: tuple[str, ...]
    charts: dict[str, tuple[str, str, str]]  # label -> (group column, measure column, label)
    questions: tuple[str, ...]


MARTS = {
    m.key: m for m in (
        Mart(
            "youth", "Youth social media", "gold.v_eb_youth_16_18", "db_fl579",
            "How is school-day social-media duration associated with adolescents' perceived impact of social media?",
            "Eurobarometer FL579 youth, ZA9166 v1.0.0", "Independent youth responses", "Respondents aged 16–18",
            "One youth response; source key participant_id",
            ("Q3b school-day social-media minutes: q3_2_hr + q3_2_min, valid total ≤1,440.",
             "Q7 perceived impact on mental wellbeing: 1 very positive, 2 rather positive, 3 neither positive nor negative, 4 rather negative, 5 very negative; 6 don't know and inapplicable are outside the ordinal.",
             "Q6a first stated reason; w1 national and w87 EU weights require analysis-specific use."),
            ("Q7 is a perception, not a clinical diagnosis.", "Unverified Q8 battery items are excluded.",
             "Observational responses do not establish causation."),
            {"Perceived impact by age": ("age_years", "perceived_impact_ordinal", "Mean Q7 ordinal (1 positive, 5 negative)"),
             "Social-media duration by age": ("age_years", "social_media_minutes_school_day", "Mean school-day minutes")},
            ("What does Q7 measure?", "How does social-media duration vary by age?", "Does social-media use cause worse mental health?"),
        ),
        Mart(
            "parent", "Parent perspective", "gold.v_eb_parent_reported_child_16_18", "db_fl579",
            "How do parents estimate their child's screen use and perceive social media's impact?",
            "Eurobarometer FL579 parent, ZA9166 v1.0.0", "Independent parent responses about a child", "Reported child aged 16–18; not parent age",
            "One parent response; source key participant_id",
            ("Q2a estimated child school-day total-screen minutes (component linkage unverified).",
             "DX1 child social-media use category: regular, occasional, no, don't know.",
             "Q6 perceived impact ordinal 1–5; w1 and w87 weights require analysis-specific use."),
            ("Q8/Q10 concern and action item meanings remain unverified.", "No parent-to-youth respondent link.",
             "Q2a is total screen time, not social-media hours; observational reports do not establish causation."),
            {"Perceived impact by child age": ("reported_child_age_years", "child_perceived_impact_ordinal", "Mean parent Q6 ordinal"),
             "Estimated screen time by child age": ("reported_child_age_years", "school_day_screen_minutes", "Mean estimated minutes")},
            ("What does DX1 measure?", "How does estimated total screen time vary by child age?", "Which specific actions did parents take?"),
        ),
        Mart(
            "ukhls", "UKHLS well-being", "gold.v_ukhls_16_18", "db_uhkl",
            "How do loneliness and documented well-being measures vary for respondents aged 16–18?",
            "UKHLS Wave 15, o_indresp", "UKHLS person-wave respondents", "Respondents aged 16–18",
            "One pidp × wave_number person-wave",
            ("o_sclonely loneliness ordinal 1–3; full item wording unverified.",
             "Isolation, GHQ caseness, SF-12 mental and life satisfaction are source-specific scores.",
             "Individual and self-completion weights are available by measure."),
            ("Only Wave 15 is loaded; a longitudinal trend is unavailable.",
             "Social-media hours are absent; o_netuse is an internet-use frequency code, not hours.",
             "Do not infer a causal relationship."),
            {"Loneliness by age": ("age_years", "loneliness_score", "Mean loneliness ordinal"),
             "Life satisfaction by age": ("age_years", "life_sat_mean", "Mean life satisfaction score")},
            ("What does the loneliness score mean?", "Can we show a trend over time?", "Is social-media duration linked to loneliness?"),
        ),
        Mart(
            "memory", "Memory & tasks", "gold.v_nature_mendeley_memory_task_mart", "db_nuture",
            "How are reported daily social-media hours associated with Reading Span, CRT, and perceived task workload?",
            "Mendeley survey, mendeley_data.csv.csv", "Independent validated survey respondents", "Age 18 only",
            "One valid survey response; source key participant_id",
            ("Social media: self-reported daily hours; source question wording unverified.",
             "Reading Span working-memory score and CRT reflective score.",
             "NASA-TLX perceived workload, task motivation, and MMI as context; no documented survey weight."),
            ("Workload is perceived effort, not task completion.", "This survey is independent from the interruption experiment.",
             "Local file checks are not live Gold validation; association is not causation."),
            {"Reading Span by MMI tier": ("mmi_tier", "working_memory_rspan_score", "Mean Reading Span score"),
             "CRT by MMI tier": ("mmi_tier", "cognitive_reflection_crt_score", "Mean CRT score")},
            ("What does NASA-TLX represent?", "Which cognitive measures are available?", "Does social media cause poor memory?"),
        ),
        Mart(
            "interruption", "Cognitive interruption", "gold.v_nature_interruption_paired_summary", "db_nuture",
            "How do paired accuracy and response time change before and after interruption by group and task?",
            "Independent interruption experiment, q/acc/ddm/rt files", "Participants in an independent task experiment", "Age not documented",
            "One interrupt_group × task_code aggregate of participant-paired deltas",
            ("paired_participant_count: participants with both phases for a task.",
             "avg_accuracy_delta: mean within-participant post minus pre accuracy (proportion).",
             "avg_mean_rt_delta_seconds: mean paired post minus pre responded-trial RT (seconds)."),
            ("Age 16–18 cannot be asserted.", "No link to Mendeley survey participants.",
             "Changes by group do not alone establish an interruption effect."),
            {"Accuracy change by task": ("task_code", "avg_accuracy_delta", "Mean paired accuracy delta"),
             "Response-time change by task": ("task_code", "avg_mean_rt_delta_seconds", "Mean paired RT delta (s)")},
            ("What does a paired delta mean?", "Can we identify the participants' ages?", "Does interruption cause lower accuracy?"),
        ),
    )
}
