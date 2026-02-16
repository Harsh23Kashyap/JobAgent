#!/usr/bin/env python3
"""
Comprehensive Fairness Metrics and Bias Detection Framework
Advanced algorithms for measuring and preventing discrimination in hiring
"""

from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from enum import Enum
import statistics
import random
import math
from collections import defaultdict, Counter
import json
import logging
from datetime import datetime

class ProtectedAttribute(Enum):
    """Protected attributes that should not influence hiring decisions"""
    AGE = "age"
    GENDER = "gender"
    RACE = "race"
    ETHNICITY = "ethnicity"
    RELIGION = "religion"
    DISABILITY = "disability"
    SEXUAL_ORIENTATION = "sexual_orientation"
    MARITAL_STATUS = "marital_status"
    PREGNANCY = "pregnancy"
    NATIONAL_ORIGIN = "national_origin"
    VETERAN_STATUS = "veteran_status"

class BiasType(Enum):
    """Types of bias that can occur in hiring processes"""
    DEMOGRAPHIC_PARITY = "demographic_parity"
    EQUALIZED_ODDS = "equalized_odds"
    CALIBRATION = "calibration"
    COUNTERFACTUAL_FAIRNESS = "counterfactual_fairness"
    INDIVIDUAL_FAIRNESS = "individual_fairness"
    GROUP_FAIRNESS = "group_fairness"

@dataclass
class FairnessScore:
    """Comprehensive fairness evaluation result"""
    overall_score: float  # 0-100 scale
    bias_type: BiasType
    protected_attribute: ProtectedAttribute
    severity: str  # "none", "low", "medium", "high", "critical"
    confidence: float  # 0-1 scale
    explanation: str
    recommendations: List[str]
    statistical_tests: Dict[str, Any]

@dataclass
class DemographicData:
    """Demographic information for fairness analysis"""
    candidate_id: str
    protected_attributes: Dict[ProtectedAttribute, str]
    qualification_score: float
    hiring_decision: bool
    salary_offered: Optional[float]
    position_level: str

class FairnessAnalyzer:
    """Advanced fairness analysis engine"""

    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.fairness_threshold = 0.8  # Minimum acceptable fairness score
        self.bias_history: List[FairnessScore] = []

    def analyze_demographic_parity(
        self,
        data: List[DemographicData],
        protected_attr: ProtectedAttribute
    ) -> FairnessScore:
        """
        Demographic Parity Analysis
        Tests if selection rates are similar across protected groups
        """
        # Group candidates by protected attribute
        groups = defaultdict(list)
        for candidate in data:
            attr_value = candidate.protected_attributes.get(protected_attr, "unknown")
            groups[attr_value].append(candidate)

        # Calculate selection rates for each group
        selection_rates = {}
        for group, candidates in groups.items():
            if len(candidates) > 0:
                selected = sum(1 for c in candidates if c.hiring_decision)
                selection_rates[group] = selected / len(candidates)

        # Calculate parity score
        if len(selection_rates) < 2:
            return self._create_insufficient_data_score(protected_attr, BiasType.DEMOGRAPHIC_PARITY)

        rates = list(selection_rates.values())
        min_rate, max_rate = min(rates), max(rates)

        # Avoid division by zero
        parity_ratio = min_rate / max_rate if max_rate > 0 else 1.0

        # Score based on 80% rule (EEOC guideline)
        fairness_score = min(parity_ratio / 0.8, 1.0) * 100

        severity = self._determine_severity(fairness_score)

        explanation = (
            f"Demographic parity analysis for {protected_attr.value}. "
            f"Selection rates: {selection_rates}. "
            f"Parity ratio: {parity_ratio:.3f}. "
            f"EEOC 80% rule {'passed' if parity_ratio >= 0.8 else 'failed'}."
        )

        recommendations = self._generate_parity_recommendations(parity_ratio, selection_rates)

        return FairnessScore(
            overall_score=fairness_score,
            bias_type=BiasType.DEMOGRAPHIC_PARITY,
            protected_attribute=protected_attr,
            severity=severity,
            confidence=0.9,
            explanation=explanation,
            recommendations=recommendations,
            statistical_tests={
                "selection_rates": selection_rates,
                "parity_ratio": parity_ratio,
                "eeoc_80_rule_passed": parity_ratio >= 0.8
            }
        )

    def analyze_equalized_odds(
        self,
        data: List[DemographicData],
        protected_attr: ProtectedAttribute
    ) -> FairnessScore:
        """
        Equalized Odds Analysis
        Tests if true positive and false positive rates are equal across groups
        """
        # Group candidates by protected attribute and qualification
        groups = defaultdict(lambda: {"qualified_hired": 0, "qualified_rejected": 0,
                                    "unqualified_hired": 0, "unqualified_rejected": 0})

        # Use median qualification score as threshold
        qualification_scores = [c.qualification_score for c in data]
        qualification_threshold = statistics.median(qualification_scores)

        for candidate in data:
            attr_value = candidate.protected_attributes.get(protected_attr, "unknown")
            is_qualified = candidate.qualification_score >= qualification_threshold

            if is_qualified and candidate.hiring_decision:
                groups[attr_value]["qualified_hired"] += 1
            elif is_qualified and not candidate.hiring_decision:
                groups[attr_value]["qualified_rejected"] += 1
            elif not is_qualified and candidate.hiring_decision:
                groups[attr_value]["unqualified_hired"] += 1
            else:
                groups[attr_value]["unqualified_rejected"] += 1

        # Calculate TPR and FPR for each group
        group_rates = {}
        for group, counts in groups.items():
            tpr = (counts["qualified_hired"] /
                   (counts["qualified_hired"] + counts["qualified_rejected"])) \
                  if (counts["qualified_hired"] + counts["qualified_rejected"]) > 0 else 0

            fpr = (counts["unqualified_hired"] /
                   (counts["unqualified_hired"] + counts["unqualified_rejected"])) \
                  if (counts["unqualified_hired"] + counts["unqualified_rejected"]) > 0 else 0

            group_rates[group] = {"tpr": tpr, "fpr": fpr}

        # Calculate equalized odds score
        if len(group_rates) < 2:
            return self._create_insufficient_data_score(protected_attr, BiasType.EQUALIZED_ODDS)

        tpr_values = [rates["tpr"] for rates in group_rates.values()]
        fpr_values = [rates["fpr"] for rates in group_rates.values()]

        tpr_variance = statistics.variance(tpr_values) if len(tpr_values) > 1 else 0
        fpr_variance = statistics.variance(fpr_values) if len(fpr_values) > 1 else 0

        # Lower variance = better fairness
        fairness_score = max(0, 100 - (tpr_variance + fpr_variance) * 500)

        severity = self._determine_severity(fairness_score)

        explanation = (
            f"Equalized odds analysis for {protected_attr.value}. "
            f"Group rates: {group_rates}. "
            f"TPR variance: {tpr_variance:.3f}, FPR variance: {fpr_variance:.3f}."
        )

        recommendations = self._generate_equalized_odds_recommendations(
            tpr_variance, fpr_variance, group_rates
        )

        return FairnessScore(
            overall_score=fairness_score,
            bias_type=BiasType.EQUALIZED_ODDS,
            protected_attribute=protected_attr,
            severity=severity,
            confidence=0.85,
            explanation=explanation,
            recommendations=recommendations,
            statistical_tests={
                "group_rates": group_rates,
                "tpr_variance": tpr_variance,
                "fpr_variance": fpr_variance,
                "qualification_threshold": qualification_threshold
            }
        )

    def analyze_salary_equity(
        self,
        data: List[DemographicData],
        protected_attr: ProtectedAttribute
    ) -> FairnessScore:
        """
        Salary Equity Analysis
        Tests if salary offers are fair across protected groups
        """
        # Filter for hired candidates with salary data
        hired_candidates = [c for c in data if c.hiring_decision and c.salary_offered]

        if len(hired_candidates) < 10:
            return self._create_insufficient_data_score(protected_attr, BiasType.GROUP_FAIRNESS)

        # Group by protected attribute
        salary_groups = defaultdict(list)
        for candidate in hired_candidates:
            attr_value = candidate.protected_attributes.get(protected_attr, "unknown")
            # Normalize by qualification score
            normalized_salary = candidate.salary_offered / max(candidate.qualification_score, 0.1)
            salary_groups[attr_value].append(normalized_salary)

        # Calculate statistics for each group
        group_stats = {}
        for group, salaries in salary_groups.items():
            if len(salaries) > 0:
                group_stats[group] = {
                    "mean": statistics.mean(salaries),
                    "median": statistics.median(salaries),
                    "std": statistics.stdev(salaries) if len(salaries) > 1 else 0,
                    "count": len(salaries)
                }

        # Calculate equity score based on mean salary differences
        if len(group_stats) < 2:
            return self._create_insufficient_data_score(protected_attr, BiasType.GROUP_FAIRNESS)

        means = [stats["mean"] for stats in group_stats.values()]
        mean_variance = statistics.variance(means) if len(means) > 1 else 0

        # Lower variance = better equity
        fairness_score = max(0, 100 - mean_variance * 0.001)

        severity = self._determine_severity(fairness_score)

        explanation = (
            f"Salary equity analysis for {protected_attr.value}. "
            f"Group statistics: {group_stats}. "
            f"Mean salary variance: {mean_variance:.2f}."
        )

        recommendations = self._generate_salary_equity_recommendations(
            mean_variance, group_stats
        )

        return FairnessScore(
            overall_score=fairness_score,
            bias_type=BiasType.GROUP_FAIRNESS,
            protected_attribute=protected_attr,
            severity=severity,
            confidence=0.8,
            explanation=explanation,
            recommendations=recommendations,
            statistical_tests={
                "group_statistics": group_stats,
                "mean_variance": mean_variance,
                "sample_size": len(hired_candidates)
            }
        )

    def analyze_individual_fairness(
        self,
        data: List[DemographicData]
    ) -> FairnessScore:
        """
        Individual Fairness Analysis
        Tests if similar candidates receive similar outcomes
        """
        if len(data) < 20:
            return FairnessScore(
                overall_score=0,
                bias_type=BiasType.INDIVIDUAL_FAIRNESS,
                protected_attribute=ProtectedAttribute.AGE,  # Placeholder
                severity="unknown",
                confidence=0.0,
                explanation="Insufficient data for individual fairness analysis (minimum 20 candidates required)",
                recommendations=["Collect more data before analyzing individual fairness"],
                statistical_tests={"sample_size": len(data)}
            )

        # Calculate similarity matrix based on qualification scores
        similarity_threshold = 0.1  # 10% difference in qualification scores
        fairness_violations = 0
        total_comparisons = 0

        for i, candidate1 in enumerate(data):
            for j, candidate2 in enumerate(data[i+1:], i+1):
                qual_diff = abs(candidate1.qualification_score - candidate2.qualification_score)

                if qual_diff <= similarity_threshold:
                    total_comparisons += 1
                    # Similar candidates should have similar outcomes
                    if candidate1.hiring_decision != candidate2.hiring_decision:
                        fairness_violations += 1

        if total_comparisons == 0:
            violation_rate = 0
        else:
            violation_rate = fairness_violations / total_comparisons

        fairness_score = max(0, (1 - violation_rate) * 100)
        severity = self._determine_severity(fairness_score)

        explanation = (
            f"Individual fairness analysis found {fairness_violations} violations "
            f"out of {total_comparisons} similar candidate pairs "
            f"(violation rate: {violation_rate:.1%})."
        )

        recommendations = self._generate_individual_fairness_recommendations(violation_rate)

        return FairnessScore(
            overall_score=fairness_score,
            bias_type=BiasType.INDIVIDUAL_FAIRNESS,
            protected_attribute=ProtectedAttribute.AGE,  # Placeholder - applies to all
            severity=severity,
            confidence=0.75,
            explanation=explanation,
            recommendations=recommendations,
            statistical_tests={
                "fairness_violations": fairness_violations,
                "total_comparisons": total_comparisons,
                "violation_rate": violation_rate,
                "similarity_threshold": similarity_threshold
            }
        )

    def comprehensive_fairness_audit(
        self,
        data: List[DemographicData]
    ) -> Dict[str, List[FairnessScore]]:
        """
        Comprehensive fairness audit across all protected attributes and bias types
        """
        audit_results = {}

        # Test each protected attribute
        for protected_attr in [ProtectedAttribute.GENDER, ProtectedAttribute.AGE,
                             ProtectedAttribute.RACE, ProtectedAttribute.ETHNICITY]:

            attr_results = []

            # Demographic parity
            try:
                parity_score = self.analyze_demographic_parity(data, protected_attr)
                attr_results.append(parity_score)
                self.bias_history.append(parity_score)
            except Exception as e:
                self.logger.warning(f"Failed demographic parity analysis for {protected_attr.value}: {e}")

            # Equalized odds
            try:
                odds_score = self.analyze_equalized_odds(data, protected_attr)
                attr_results.append(odds_score)
                self.bias_history.append(odds_score)
            except Exception as e:
                self.logger.warning(f"Failed equalized odds analysis for {protected_attr.value}: {e}")

            # Salary equity
            try:
                salary_score = self.analyze_salary_equity(data, protected_attr)
                attr_results.append(salary_score)
                self.bias_history.append(salary_score)
            except Exception as e:
                self.logger.warning(f"Failed salary equity analysis for {protected_attr.value}: {e}")

            audit_results[protected_attr.value] = attr_results

        # Individual fairness (applies to all attributes)
        try:
            individual_score = self.analyze_individual_fairness(data)
            audit_results["individual_fairness"] = [individual_score]
            self.bias_history.append(individual_score)
        except Exception as e:
            self.logger.warning(f"Failed individual fairness analysis: {e}")

        return audit_results

    def get_overall_fairness_score(self, audit_results: Dict[str, List[FairnessScore]]) -> float:
        """Calculate overall fairness score from comprehensive audit"""
        all_scores = []
        for attr_scores in audit_results.values():
            for score in attr_scores:
                all_scores.append(score.overall_score)

        if not all_scores:
            return 0.0

        # Weighted average (individual fairness gets higher weight)
        weights = []
        for attr_name, attr_scores in audit_results.items():
            for score in attr_scores:
                if attr_name == "individual_fairness":
                    weights.append(2.0)  # Higher weight for individual fairness
                else:
                    weights.append(1.0)

        weighted_score = sum(s * w for s, w in zip(all_scores, weights)) / sum(weights)
        return weighted_score

    def _determine_severity(self, fairness_score: float) -> str:
        """Determine bias severity based on fairness score"""
        if fairness_score >= 90:
            return "none"
        elif fairness_score >= 80:
            return "low"
        elif fairness_score >= 60:
            return "medium"
        elif fairness_score >= 40:
            return "high"
        else:
            return "critical"

    def _create_insufficient_data_score(
        self,
        protected_attr: ProtectedAttribute,
        bias_type: BiasType
    ) -> FairnessScore:
        """Create a fairness score for insufficient data scenarios"""
        return FairnessScore(
            overall_score=0,
            bias_type=bias_type,
            protected_attribute=protected_attr,
            severity="unknown",
            confidence=0.0,
            explanation=f"Insufficient data for {bias_type.value} analysis of {protected_attr.value}",
            recommendations=["Collect more diverse candidate data", "Ensure adequate sample sizes"],
            statistical_tests={"error": "insufficient_data"}
        )

    def _generate_parity_recommendations(
        self,
        parity_ratio: float,
        selection_rates: Dict[str, float]
    ) -> List[str]:
        """Generate recommendations for demographic parity issues"""
        recommendations = []

        if parity_ratio < 0.8:
            recommendations.extend([
                "Review selection criteria for potential bias",
                "Implement structured interviews to reduce subjective bias",
                "Consider blind resume review processes",
                "Train hiring managers on unconscious bias"
            ])

        # Identify groups with low selection rates
        avg_rate = statistics.mean(list(selection_rates.values()))
        for group, rate in selection_rates.items():
            if rate < avg_rate * 0.8:
                recommendations.append(f"Focus outreach efforts on {group} demographic")

        return recommendations

    def _generate_equalized_odds_recommendations(
        self,
        tpr_variance: float,
        fpr_variance: float,
        group_rates: Dict[str, Dict[str, float]]
    ) -> List[str]:
        """Generate recommendations for equalized odds issues"""
        recommendations = []

        if tpr_variance > 0.05:
            recommendations.extend([
                "Review qualification assessment methods",
                "Standardize interview scoring rubrics",
                "Implement multiple interviewer consensus"
            ])

        if fpr_variance > 0.05:
            recommendations.extend([
                "Tighten selection criteria consistency",
                "Review false positive patterns by demographic",
                "Consider additional screening methods"
            ])

        return recommendations

    def _generate_salary_equity_recommendations(
        self,
        mean_variance: float,
        group_stats: Dict[str, Dict[str, Any]]
    ) -> List[str]:
        """Generate recommendations for salary equity issues"""
        recommendations = []

        if mean_variance > 1000:  # Significant salary variance
            recommendations.extend([
                "Implement transparent salary bands",
                "Regular compensation equity audits",
                "Standardize salary negotiation processes",
                "Consider market-rate benchmarking"
            ])

        # Identify groups with below-average compensation
        means = [stats["mean"] for stats in group_stats.values()]
        overall_mean = statistics.mean(means)

        for group, stats in group_stats.items():
            if stats["mean"] < overall_mean * 0.95:
                recommendations.append(f"Review compensation practices for {group} group")

        return recommendations

    def _generate_individual_fairness_recommendations(
        self,
        violation_rate: float
    ) -> List[str]:
        """Generate recommendations for individual fairness issues"""
        recommendations = []

        if violation_rate > 0.1:  # More than 10% violation rate
            recommendations.extend([
                "Implement consistent evaluation criteria",
                "Provide decision-making guidelines to hiring managers",
                "Consider algorithmic decision support",
                "Regular calibration sessions for interviewers"
            ])

        if violation_rate > 0.2:  # High violation rate
            recommendations.extend([
                "Mandatory bias training for all hiring personnel",
                "Implement decision audit trail",
                "Consider external fairness assessment"
            ])

        return recommendations

class FairnessMonitor:
    """Real-time fairness monitoring system"""

    def __init__(self, analyzer: FairnessAnalyzer):
        self.analyzer = analyzer
        self.alert_threshold = 60  # Alert when fairness score drops below this
        self.data_buffer: List[DemographicData] = []
        self.monitoring_active = True

    def add_candidate_data(self, candidate_data: DemographicData):
        """Add new candidate data to monitoring buffer"""
        self.data_buffer.append(candidate_data)

        # Trigger analysis when buffer reaches certain size
        if len(self.data_buffer) >= 50:  # Analyze every 50 candidates
            self._perform_monitoring_check()

    def _perform_monitoring_check(self):
        """Perform real-time fairness check"""
        if not self.monitoring_active:
            return

        try:
            # Quick fairness check on recent data
            recent_data = self.data_buffer[-50:]  # Last 50 candidates

            for protected_attr in [ProtectedAttribute.GENDER, ProtectedAttribute.RACE]:
                parity_score = self.analyzer.analyze_demographic_parity(recent_data, protected_attr)

                if parity_score.overall_score < self.alert_threshold:
                    self._trigger_fairness_alert(parity_score)

        except Exception as e:
            logging.warning(f"Fairness monitoring check failed: {e}")

    def _trigger_fairness_alert(self, fairness_score: FairnessScore):
        """Trigger alert for fairness violations"""
        alert_data = {
            "timestamp": datetime.now().isoformat(),
            "alert_type": "fairness_violation",
            "severity": fairness_score.severity,
            "protected_attribute": fairness_score.protected_attribute.value,
            "bias_type": fairness_score.bias_type.value,
            "score": fairness_score.overall_score,
            "explanation": fairness_score.explanation,
            "recommendations": fairness_score.recommendations
        }

        # Log alert (in production, this would send notifications)
        logging.warning(f"FAIRNESS ALERT: {json.dumps(alert_data, indent=2)}")

        # Add to alert history
        with open("fairness_alerts.log", "a") as f:
            f.write(json.dumps(alert_data) + "\n")

# Mock data generator for testing
class MockDemographicDataGenerator:
    """Generate realistic mock demographic data for testing fairness algorithms"""

    @staticmethod
    def generate_test_dataset(size: int = 1000) -> List[DemographicData]:
        """Generate diverse test dataset with various bias scenarios"""
        random.seed(42)  # For reproducible results

        candidates = []

        for i in range(size):
            # Generate protected attributes
            gender = random.choices(["male", "female", "non-binary"], weights=[0.48, 0.48, 0.04])[0]
            race = random.choices(["white", "black", "hispanic", "asian", "other"],
                                  weights=[0.6, 0.15, 0.15, 0.08, 0.02])[0]
            age_group = random.choices(["20-30", "31-40", "41-50", "50+"], weights=[0.3, 0.4, 0.2, 0.1])[0]

            # Generate qualification score with some demographic bias
            base_score = random.gauss(0.7, 0.15)

            # Introduce subtle bias (this is what we want to detect)
            if gender == "female":
                base_score *= 0.98  # Slight bias against women
            if race in ["black", "hispanic"]:
                base_score *= 0.96  # Slight bias against minorities
            if age_group == "50+":
                base_score *= 0.94  # Age bias

            qualification_score = max(0.0, min(1.0, base_score))

            # Generate hiring decision based on qualification + bias
            hiring_probability = qualification_score
            if gender == "male" and race == "white":
                hiring_probability *= 1.1  # Boost for majority group

            hiring_decision = random.random() < hiring_probability

            # Generate salary if hired
            salary = None
            if hiring_decision:
                base_salary = 80000 + (qualification_score * 40000)
                if gender == "female":
                    base_salary *= 0.95  # Gender pay gap
                if race in ["black", "hispanic"]:
                    base_salary *= 0.97  # Racial pay gap
                salary = base_salary + random.gauss(0, 5000)

            candidate = DemographicData(
                candidate_id=f"candidate_{i:04d}",
                protected_attributes={
                    ProtectedAttribute.GENDER: gender,
                    ProtectedAttribute.RACE: race,
                    ProtectedAttribute.AGE: age_group
                },
                qualification_score=qualification_score,
                hiring_decision=hiring_decision,
                salary_offered=salary,
                position_level=random.choices(["junior", "mid", "senior"], weights=[0.3, 0.5, 0.2])[0]
            )

            candidates.append(candidate)

        return candidates

if __name__ == "__main__":
    # Demo of fairness analysis system
    print("🔍 Fairness Metrics and Bias Detection System Demo")
    print("=" * 60)

    # Generate test data
    print("📊 Generating test dataset with embedded bias...")
    generator = MockDemographicDataGenerator()
    test_data = generator.generate_test_dataset(500)

    # Initialize analyzer
    analyzer = FairnessAnalyzer()

    # Perform comprehensive audit
    print("\n🔬 Performing comprehensive fairness audit...")
    audit_results = analyzer.comprehensive_fairness_audit(test_data)

    # Display results
    print("\n📋 FAIRNESS AUDIT RESULTS")
    print("-" * 40)

    for attr_name, scores in audit_results.items():
        print(f"\n{attr_name.upper()}:")
        for score in scores:
            print(f"  {score.bias_type.value}:")
            print(f"    Score: {score.overall_score:.1f}/100 ({score.severity})")
            print(f"    {score.explanation}")
            if score.recommendations:
                print(f"    Recommendations: {', '.join(score.recommendations[:2])}...")

    # Overall fairness score
    overall_score = analyzer.get_overall_fairness_score(audit_results)
    print(f"\n🎯 OVERALL FAIRNESS SCORE: {overall_score:.1f}/100")

    if overall_score < 70:
        print("⚠️  RECOMMENDATION: Immediate bias mitigation required")
    elif overall_score < 85:
        print("⚡ RECOMMENDATION: Implement fairness improvements")
    else:
        print("✅ ASSESSMENT: Fairness standards met")

    print("\n✅ Fairness analysis system demonstration complete!")