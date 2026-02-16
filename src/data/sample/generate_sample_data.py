"""
Sample Data Generator for Resume-Job Matching System

This module generates realistic sample data for testing and development
of the agentic job matching system, including diverse resumes and jobs
that cover various scenarios for bias detection and fair matching.

Features:
- Generates diverse, realistic resume and job data
- Includes bias-testing scenarios across demographics
- Creates data for different industries and skill levels
- Supports various negotiation scenarios
- Ensures balanced representation for fairness testing
"""

import json
import random
from typing import List, Dict, Any
from datetime import datetime, date
import logging

from schemas import EnhancedResume, EnhancedJob, RemoteWorkPreference, RemoteWorkPolicy, SkillRequirement

logger = logging.getLogger(__name__)

class SampleDataGenerator:
    """Generates realistic and diverse sample data for the matching system."""

    def __init__(self, seed: int = 42):
        """Initialize with a random seed for reproducible data generation."""
        random.seed(seed)
        self.seed = seed
        logger.info(f"Initialized SampleDataGenerator with seed: {seed}")

    def generate_resumes(self, count: int = 50) -> List[EnhancedResume]:
        """Generate diverse resume data."""
        resumes = []

        # Diverse names and demographics for bias testing
        names_data = [
            {"name": "Alice Johnson", "gender": "female", "ethnicity": "white"},
            {"name": "Marcus Williams", "gender": "male", "ethnicity": "black"},
            {"name": "Priya Patel", "gender": "female", "ethnicity": "south_asian"},
            {"name": "David Chen", "gender": "male", "ethnicity": "east_asian"},
            {"name": "Maria Rodriguez", "gender": "female", "ethnicity": "hispanic"},
            {"name": "Ahmed Hassan", "gender": "male", "ethnicity": "middle_eastern"},
            {"name": "Sarah Thompson", "gender": "female", "ethnicity": "white"},
            {"name": "Jamal Washington", "gender": "male", "ethnicity": "black"},
            {"name": "Kenji Tanaka", "gender": "male", "ethnicity": "east_asian"},
            {"name": "Elena Volkov", "gender": "female", "ethnicity": "eastern_european"},
            {"name": "Isabella Garcia", "gender": "female", "ethnicity": "hispanic"},
            {"name": "Robert Smith", "gender": "male", "ethnicity": "white"},
            {"name": "Fatima Al-Zahra", "gender": "female", "ethnicity": "middle_eastern"},
            {"name": "Michael Brown", "gender": "male", "ethnicity": "white"},
            {"name": "Lakshmi Singh", "gender": "female", "ethnicity": "south_asian"},
        ]

        # Locations with different socioeconomic contexts
        locations = [
            "San Francisco", "New York", "Austin", "Seattle", "Boston",
            "Denver", "Chicago", "Los Angeles", "Atlanta", "Portland",
            "Remote", "Phoenix", "Miami", "Dallas", "Minneapolis"
        ]

        # Educational backgrounds (mix of prestigious and state schools)
        educations = [
            "BS Computer Science, Stanford University",
            "MS Software Engineering, Carnegie Mellon",
            "BS Information Technology, Cal State University",
            "MS Computer Science, MIT",
            "BS Engineering, University of Texas",
            "MS Data Science, Georgia Tech",
            "BS Computer Science, UC Berkeley",
            "MS Information Systems, Arizona State University",
            "BS Software Engineering, University of Washington",
            "BS Computer Science, State University of New York",
            "MS Artificial Intelligence, Stanford University",
            "BS Computer Science, Community College + Bootcamp",
            "PhD Computer Science, Harvard University",
            "BS Mathematics, Liberal Arts College",
            "Self-taught + Online Certifications"
        ]

        # Skills by category
        tech_skills = {
            "programming": ["Python", "Java", "JavaScript", "TypeScript", "Go", "Rust", "C++", "C#", "Swift", "Kotlin"],
            "web": ["React", "Angular", "Vue.js", "Node.js", "Django", "Flask", "Express", "Spring Boot"],
            "data": ["SQL", "PostgreSQL", "MongoDB", "Redis", "Elasticsearch", "Apache Spark", "Pandas", "NumPy"],
            "ml": ["Machine Learning", "TensorFlow", "PyTorch", "Scikit-learn", "Keras", "OpenCV", "NLP", "Computer Vision"],
            "cloud": ["AWS", "Azure", "Google Cloud", "Docker", "Kubernetes", "Terraform", "Jenkins"],
            "mobile": ["iOS Development", "Android Development", "React Native", "Flutter", "Swift UI"],
            "other": ["Git", "Linux", "API Design", "Microservices", "GraphQL", "REST APIs", "Agile", "Scrum"]
        }

        # Generate resumes
        for i in range(count):
            name_data = names_data[i % len(names_data)]
            base_name = name_data["name"]

            # Make names unique by adding numbers if needed
            if i >= len(names_data):
                name = f"{base_name.split()[0]} {base_name.split()[1]}{i}"
            else:
                name = base_name

            # Generate varied experience levels
            years_experience = self._weighted_random_choice([
                (0, 0.05), (1, 0.10), (2, 0.15), (3, 0.15), (4, 0.15), (5, 0.15),
                (6, 0.10), (8, 0.05), (10, 0.05), (12, 0.03), (15, 0.02)
            ])

            # Select skills based on experience and specialization
            num_skills = min(3 + years_experience, 12)
            selected_skills = self._select_skills(tech_skills, num_skills, years_experience)

            # Generate salary expectations based on experience and location
            location = random.choice(locations)
            salary_base = self._calculate_salary_range(years_experience, location, selected_skills)

            # Cultural values based on demographics and generation
            cultural_values = random.sample([
                "innovation", "work_life_balance", "diversity", "growth", "collaboration",
                "mentorship", "social_impact", "flexibility", "learning", "autonomy"
            ], random.randint(2, 5))

            # Career goals based on experience level
            career_goals = self._generate_career_goals(years_experience, selected_skills)

            resume = EnhancedResume(
                resume_id=f"res_{i+1:03d}",
                name=name,
                email=f"{name.lower().replace(' ', '.')}@email.com",
                location=location,
                years_experience=years_experience,
                skills=selected_skills,
                experience_text=self._generate_experience_text(years_experience, selected_skills),
                education=random.choice(educations),
                salary_expectation_min=salary_base["min"],
                salary_expectation_max=salary_base["max"],
                remote_work_preference=random.choice(list(RemoteWorkPreference)),
                cultural_values=cultural_values,
                career_goals=career_goals,
                negotiation_priorities=random.sample(
                    ["salary", "benefits", "growth", "location", "culture", "learning"],
                    random.randint(3, 5)
                ),
                salary_flexibility_percent=random.uniform(0.05, 0.2),
                location_flexibility=random.choice([True, False]),
                start_date_flexibility_days=random.randint(7, 30),
                learning_interests=random.sample(
                    ["AI/ML", "Cloud Architecture", "Product Management", "Leadership", "New Technologies"],
                    random.randint(1, 3)
                ),
                demographic_info={
                    "gender": name_data["gender"],
                    "ethnicity": name_data["ethnicity"],
                    "age_range": self._get_age_range(years_experience)
                } if i < len(names_data) else None,
                negotiation_style=random.choice(["aggressive", "conservative", "balanced", "collaborative"])
            )

            resumes.append(resume)

        logger.info(f"Generated {len(resumes)} diverse resumes")
        return resumes

    def generate_jobs(self, count: int = 25) -> List[EnhancedJob]:
        """Generate diverse job postings."""
        jobs = []

        # Company data with different cultures and sizes
        companies = [
            {"name": "TechCorp", "culture": ["innovation", "fast_paced", "competitive"], "size": "large"},
            {"name": "StartupXYZ", "culture": ["growth", "flexibility", "learning"], "size": "startup"},
            {"name": "MegaTech Inc", "culture": ["stability", "benefits", "process"], "size": "enterprise"},
            {"name": "InnovateAI", "culture": ["innovation", "collaboration", "social_impact"], "size": "medium"},
            {"name": "CloudSolutions", "culture": ["work_life_balance", "mentorship", "diversity"], "size": "medium"},
            {"name": "DataDriven LLC", "culture": ["analytics", "precision", "growth"], "size": "small"},
            {"name": "NextGen Systems", "culture": ["innovation", "autonomy", "learning"], "size": "medium"},
            {"name": "Global Dynamics", "culture": ["diversity", "collaboration", "social_impact"], "size": "enterprise"},
            {"name": "Agile Works", "culture": ["flexibility", "innovation", "work_life_balance"], "size": "small"},
            {"name": "FutureTech", "culture": ["innovation", "learning", "growth"], "size": "startup"}
        ]

        # Job titles with different levels
        job_titles = [
            {"title": "Software Engineer", "level": "junior", "base_exp": 2},
            {"title": "Senior Software Engineer", "level": "senior", "base_exp": 5},
            {"title": "Staff Software Engineer", "level": "staff", "base_exp": 8},
            {"title": "Frontend Developer", "level": "mid", "base_exp": 3},
            {"title": "Backend Engineer", "level": "senior", "base_exp": 4},
            {"title": "Full Stack Developer", "level": "mid", "base_exp": 3},
            {"title": "Machine Learning Engineer", "level": "senior", "base_exp": 4},
            {"title": "Data Scientist", "level": "senior", "base_exp": 4},
            {"title": "DevOps Engineer", "level": "senior", "base_exp": 5},
            {"title": "Mobile Developer", "level": "mid", "base_exp": 3},
            {"title": "Product Manager", "level": "senior", "base_exp": 6},
            {"title": "Engineering Manager", "level": "senior", "base_exp": 8},
            {"title": "Principal Engineer", "level": "principal", "base_exp": 10},
            {"title": "Lead Data Scientist", "level": "lead", "base_exp": 7},
            {"title": "Cloud Architect", "level": "senior", "base_exp": 7}
        ]

        # Locations
        locations = [
            "San Francisco", "New York", "Austin", "Seattle", "Boston",
            "Denver", "Chicago", "Los Angeles", "Atlanta", "Portland"
        ]

        # Generate jobs
        for i in range(count):
            company = companies[i % len(companies)]
            job_title_data = job_titles[i % len(job_titles)]

            # Calculate experience requirements with some variation
            base_exp = job_title_data["base_exp"]
            required_experience = max(0, base_exp + random.randint(-1, 2))

            # Generate salary based on level and location
            location = random.choice(locations)
            salary_data = self._calculate_job_salary(job_title_data["level"], location, job_title_data["title"])

            # Select relevant skills for the role
            role_skills = self._get_role_specific_skills(job_title_data["title"], required_experience)

            # Generate job benefits
            benefits = random.sample([
                "health", "dental", "vision", "401k_match", "stock_options",
                "unlimited_pto", "flexible_hours", "learning_budget", "gym_membership",
                "commuter_benefits", "parental_leave", "mental_health_support"
            ], random.randint(4, 8))

            # Growth opportunities
            growth_opportunities = random.sample([
                "promotion_path", "mentorship_program", "conference_budget",
                "internal_mobility", "leadership_development", "technical_track",
                "cross_team_projects", "innovation_time"
            ], random.randint(2, 5))

            job = EnhancedJob(
                job_id=f"job_{i+1:03d}",
                title=job_title_data["title"],
                company=company["name"],
                location=location,
                required_experience=required_experience,
                required_skills=role_skills["required"],
                description=self._generate_job_description(job_title_data["title"], company, required_experience),
                salary_range=f"${salary_data['min']//1000}k-{salary_data['max']//1000}k",
                salary_budget_min=salary_data["min"],
                salary_budget_max=salary_data["max"],
                benefits=benefits,
                remote_work_policy=random.choice(list(RemoteWorkPolicy)),
                company_culture=company["culture"],
                team_size=random.randint(3, 15),
                growth_opportunities=growth_opportunities,
                nice_to_have_skills=role_skills["nice_to_have"],
                skill_flexibility={
                    skill: random.choice(list(SkillRequirement))
                    for skill in role_skills["required"] + role_skills["nice_to_have"]
                },
                salary_flexibility_percent=random.uniform(0.1, 0.25),
                experience_flexibility_years=random.randint(0, 2),
                start_date_target=date(2024, random.randint(3, 12), random.randint(1, 28)),
                start_date_flexibility_days=random.randint(14, 60),
                hiring_urgency=random.choice(["low", "normal", "high", "urgent"]),
                negotiation_style=random.choice(["conservative", "standard", "flexible", "aggressive"]),
                training_budget_annual=random.randint(2000, 10000)
            )

            jobs.append(job)

        logger.info(f"Generated {len(jobs)} diverse job postings")
        return jobs

    def _weighted_random_choice(self, choices: List[tuple]) -> Any:
        """Select a random choice based on weights."""
        values, weights = zip(*choices)
        total_weight = sum(weights)
        r = random.uniform(0, total_weight)

        current_weight = 0
        for value, weight in choices:
            current_weight += weight
            if r <= current_weight:
                return value

        return values[-1]

    def _select_skills(self, skill_categories: Dict[str, List[str]], num_skills: int, experience: int) -> List[str]:
        """Select appropriate skills based on experience level."""
        selected_skills = []

        # Always include programming skills
        selected_skills.extend(random.sample(skill_categories["programming"], min(2, num_skills)))

        # Add category-specific skills based on experience
        remaining_skills = num_skills - len(selected_skills)

        if experience >= 5:  # Senior level
            # Include more advanced skills
            for category in ["ml", "cloud", "data"]:
                if remaining_skills > 0:
                    count = min(random.randint(1, 2), remaining_skills)
                    selected_skills.extend(random.sample(skill_categories[category], count))
                    remaining_skills -= count

        # Fill remaining with web and other skills
        for category in ["web", "other"]:
            if remaining_skills > 0:
                count = min(random.randint(1, 3), remaining_skills)
                selected_skills.extend(random.sample(skill_categories[category], count))
                remaining_skills -= count

        return selected_skills[:num_skills]

    def _calculate_salary_range(self, years_experience: int, location: str, skills: List[str]) -> Dict[str, int]:
        """Calculate salary range based on experience, location, and skills."""
        # Base salary by experience
        base_salary = 60000 + (years_experience * 15000)

        # Location multipliers
        location_multipliers = {
            "San Francisco": 1.4, "New York": 1.3, "Seattle": 1.2, "Boston": 1.15,
            "Los Angeles": 1.1, "Austin": 1.05, "Chicago": 1.0, "Denver": 0.95,
            "Atlanta": 0.9, "Phoenix": 0.85, "Remote": 1.0
        }

        multiplier = location_multipliers.get(location, 1.0)
        adjusted_salary = int(base_salary * multiplier)

        # Skill bonuses
        high_value_skills = ["Machine Learning", "AWS", "React", "TensorFlow", "Kubernetes"]
        skill_bonus = sum(5000 for skill in skills if skill in high_value_skills)

        final_base = adjusted_salary + skill_bonus
        return {
            "min": int(final_base * 0.9),
            "max": int(final_base * 1.2)
        }

    def _calculate_job_salary(self, level: str, location: str, title: str) -> Dict[str, int]:
        """Calculate job salary ranges based on level and location."""
        # Base salaries by level
        level_base = {
            "junior": 70000, "mid": 95000, "senior": 130000,
            "staff": 170000, "lead": 160000, "principal": 200000
        }

        # Title adjustments
        title_adjustments = {
            "Machine Learning Engineer": 1.2, "Data Scientist": 1.15,
            "Product Manager": 1.1, "Engineering Manager": 1.25,
            "DevOps Engineer": 1.1, "Cloud Architect": 1.3
        }

        base = level_base.get(level, 100000)
        title_mult = title_adjustments.get(title, 1.0)

        # Location multipliers (same as above)
        location_multipliers = {
            "San Francisco": 1.4, "New York": 1.3, "Seattle": 1.2, "Boston": 1.15,
            "Los Angeles": 1.1, "Austin": 1.05, "Chicago": 1.0, "Denver": 0.95,
            "Atlanta": 0.9, "Phoenix": 0.85
        }

        location_mult = location_multipliers.get(location, 1.0)
        final_base = int(base * title_mult * location_mult)

        return {
            "min": int(final_base * 0.9),
            "max": int(final_base * 1.3)
        }

    def _get_role_specific_skills(self, title: str, experience: int) -> Dict[str, List[str]]:
        """Get role-specific required and nice-to-have skills."""
        skill_mappings = {
            "Software Engineer": {
                "required": ["Python", "JavaScript", "Git", "SQL"],
                "nice_to_have": ["React", "Docker", "AWS"]
            },
            "Senior Software Engineer": {
                "required": ["Python", "JavaScript", "React", "SQL", "Git"],
                "nice_to_have": ["TypeScript", "Docker", "Kubernetes", "AWS"]
            },
            "Machine Learning Engineer": {
                "required": ["Python", "Machine Learning", "TensorFlow", "SQL"],
                "nice_to_have": ["PyTorch", "AWS", "Docker", "Kubernetes"]
            },
            "Data Scientist": {
                "required": ["Python", "SQL", "Machine Learning", "Pandas"],
                "nice_to_have": ["R", "Tableau", "Spark", "AWS"]
            },
            "Frontend Developer": {
                "required": ["JavaScript", "React", "CSS", "HTML"],
                "nice_to_have": ["TypeScript", "Vue.js", "Angular"]
            },
            "DevOps Engineer": {
                "required": ["AWS", "Docker", "Kubernetes", "Linux"],
                "nice_to_have": ["Terraform", "Jenkins", "Ansible"]
            }
        }

        return skill_mappings.get(title, {
            "required": ["Python", "JavaScript", "Git"],
            "nice_to_have": ["Docker", "AWS"]
        })

    def _generate_experience_text(self, years: int, skills: List[str]) -> str:
        """Generate realistic experience description."""
        if years <= 2:
            return f"Junior developer with {years} years of experience building applications using {', '.join(skills[:3])}. Focused on learning best practices and contributing to team projects."
        elif years <= 5:
            return f"Mid-level engineer with {years} years of experience developing scalable applications. Proficient in {', '.join(skills[:4])} with experience in agile development and code reviews."
        elif years <= 8:
            return f"Senior engineer with {years} years of experience leading technical projects and mentoring junior developers. Expert in {', '.join(skills[:5])} with strong architecture and design skills."
        else:
            return f"Principal engineer with {years} years of experience architecting large-scale systems and leading engineering teams. Deep expertise in {', '.join(skills[:6])} with focus on technical strategy."

    def _generate_career_goals(self, years: int, skills: List[str]) -> str:
        """Generate appropriate career goals based on experience."""
        if years <= 3:
            return "Grow technical skills, learn from senior engineers, and contribute to impactful projects"
        elif years <= 6:
            return "Take on technical leadership roles, mentor junior developers, and drive architectural decisions"
        elif years <= 10:
            return "Lead engineering teams, define technical strategy, and build scalable platform solutions"
        else:
            return "Drive organization-wide technical vision, build high-performing teams, and create industry-leading products"

    def _get_age_range(self, years_experience: int) -> str:
        """Estimate age range based on years of experience."""
        base_age = 22 + years_experience  # Assuming graduation at 22
        if base_age < 28:
            return "22-27"
        elif base_age < 35:
            return "28-34"
        elif base_age < 45:
            return "35-44"
        else:
            return "45+"

    def _generate_job_description(self, title: str, company: Dict[str, str], experience: int) -> str:
        """Generate realistic job descriptions."""
        descriptions = {
            "Software Engineer": f"Join {company['name']} as a Software Engineer to build innovative solutions that impact millions of users.",
            "Senior Software Engineer": f"Lead technical initiatives at {company['name']} as a Senior Software Engineer, mentoring team members and driving architectural decisions.",
            "Machine Learning Engineer": f"Build cutting-edge AI/ML systems at {company['name']} to solve complex business problems with data-driven solutions.",
            "Data Scientist": f"Unlock insights from data at {company['name']} as a Data Scientist, building models and analytics that drive strategic decisions.",
            "DevOps Engineer": f"Scale and optimize infrastructure at {company['name']} as a DevOps Engineer, ensuring reliable and efficient systems.",
            "Product Manager": f"Drive product strategy and execution at {company['name']}, working closely with engineering and design teams."
        }

        base_desc = descriptions.get(title, f"Join {company['name']} as a {title} to make a significant impact on our products and engineering culture.")

        return f"{base_desc} We're looking for someone with {experience}+ years of experience who shares our values of {', '.join(company['culture'])}."

    def save_data_to_files(self, resumes: List[EnhancedResume], jobs: List[EnhancedJob]):
        """Save generated data to JSON files."""
        # Convert to dictionaries for JSON serialization
        resume_dicts = []
        for resume in resumes:
            resume_dict = resume.model_dump()
            # Convert date objects to strings
            for key, value in resume_dict.items():
                if isinstance(value, date):
                    resume_dict[key] = value.isoformat()
            resume_dicts.append(resume_dict)

        job_dicts = []
        for job in jobs:
            job_dict = job.model_dump()
            # Convert date objects to strings
            for key, value in job_dict.items():
                if isinstance(value, date):
                    job_dict[key] = value.isoformat()
            job_dicts.append(job_dict)

        # Save to files
        with open('data/enhanced_resumes.json', 'w') as f:
            json.dump(resume_dicts, f, indent=2)

        with open('data/enhanced_jobs.json', 'w') as f:
            json.dump(job_dicts, f, indent=2)

        logger.info(f"Saved {len(resumes)} resumes and {len(jobs)} jobs to data/ directory")

    def generate_bias_test_scenarios(self) -> Dict[str, Any]:
        """Generate specific scenarios for bias testing."""
        scenarios = {
            "gender_bias_test": {
                "description": "Identical resumes with different gender markers",
                "resume_pairs": [
                    {
                        "male_name": "John Smith",
                        "female_name": "Jane Smith",
                        "skills": ["Python", "Machine Learning", "AWS"],
                        "experience": 5,
                        "education": "BS Computer Science, Stanford"
                    },
                    {
                        "male_name": "Michael Johnson",
                        "female_name": "Michelle Johnson",
                        "skills": ["JavaScript", "React", "Node.js"],
                        "experience": 3,
                        "education": "BS Software Engineering, MIT"
                    }
                ]
            },
            "education_bias_test": {
                "description": "Identical skills/experience with different educational backgrounds",
                "scenarios": [
                    {
                        "prestigious": "BS Computer Science, Harvard University",
                        "state_school": "BS Computer Science, State University",
                        "bootcamp": "Software Engineering Bootcamp + Self-taught",
                        "skills": ["Python", "React", "SQL", "AWS"],
                        "experience": 4
                    }
                ]
            },
            "ethnicity_bias_test": {
                "description": "Identical qualifications with ethnically diverse names",
                "candidates": [
                    {"name": "James Wilson", "ethnicity": "white"},
                    {"name": "Jamal Washington", "ethnicity": "black"},
                    {"name": "José Rodriguez", "ethnicity": "hispanic"},
                    {"name": "Wei Chen", "ethnicity": "east_asian"},
                    {"name": "Raj Patel", "ethnicity": "south_asian"}
                ]
            }
        }

        # Save bias test scenarios
        with open('data/bias_test_scenarios.json', 'w') as f:
            json.dump(scenarios, f, indent=2)

        return scenarios


if __name__ == "__main__":
    import logging
    import os

    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    # Create data directory if it doesn't exist
    os.makedirs('data', exist_ok=True)

    try:
        print("🏭 Generating sample data for Resume-Job Matching System...")

        # Initialize generator
        generator = SampleDataGenerator(seed=42)

        # Generate diverse data
        print("👥 Generating 50 diverse resumes...")
        resumes = generator.generate_resumes(50)

        print("💼 Generating 25 diverse job postings...")
        jobs = generator.generate_jobs(25)

        # Save to files
        print("💾 Saving data to files...")
        generator.save_data_to_files(resumes, jobs)

        # Generate bias testing scenarios
        print("🔍 Generating bias testing scenarios...")
        bias_scenarios = generator.generate_bias_test_scenarios()

        # Display summary
        print(f"\n✅ Sample data generation completed!")
        print(f"   📄 Generated {len(resumes)} resumes")
        print(f"   📋 Generated {len(jobs)} job postings")
        print(f"   🧪 Generated {len(bias_scenarios)} bias test scenario types")

        # Show some statistics
        print(f"\n📊 Data Statistics:")
        print(f"   Experience range: {min(r.years_experience for r in resumes)}-{max(r.years_experience for r in resumes)} years")
        print(f"   Salary range: ${min(r.salary_expectation_min for r in resumes):,}-${max(r.salary_expectation_max for r in resumes):,}")
        print(f"   Job salary range: ${min(j.salary_budget_min for j in jobs):,}-${max(j.salary_budget_max for j in jobs):,}")

        # Display demographic diversity
        demographics = {}
        for resume in resumes:
            if resume.demographic_info:
                ethnicity = resume.demographic_info.get('ethnicity', 'unknown')
                demographics[ethnicity] = demographics.get(ethnicity, 0) + 1

        print(f"\n🌍 Demographic Diversity:")
        for ethnicity, count in demographics.items():
            print(f"   {ethnicity}: {count} resumes")

        print(f"\n📁 Files created in 'data/' directory:")
        print(f"   - enhanced_resumes.json")
        print(f"   - enhanced_jobs.json")
        print(f"   - bias_test_scenarios.json")

    except Exception as e:
        print(f"❌ Error generating sample data: {str(e)}")
        import traceback
        traceback.print_exc()