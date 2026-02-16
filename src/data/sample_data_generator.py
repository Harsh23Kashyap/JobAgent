"""
Sample data generator for testing multi-modal similarity and other features
"""

import json
import random
from typing import Dict, Any, List
from datetime import datetime, timedelta
import uuid

from src.data.models import ResumeModel, JobModel
from src.data.data_manager import DataManager
from src.utils.logger import get_logger

logger = get_logger(__name__, "sample_data")

class SampleDataGenerator:
    """Generate sample resumes and jobs for testing"""

    def __init__(self):
        self.data_manager = DataManager()

    def generate_sample_resumes(self, count: int = 20) -> List[ResumeModel]:
        """Generate sample resumes with diverse backgrounds"""
        resumes = []

        # Define sample data pools
        names = [
            "Alice Johnson", "Bob Chen", "Carol Davis", "David Rodriguez", "Emma Wilson",
            "Frank Thompson", "Grace Kim", "Henry Martinez", "Isabella Brown", "Jack Lee",
            "Katy Singh", "Liam O'Connor", "Mia Jackson", "Noah Smith", "Olivia Garcia",
            "Peter Adams", "Quinn Taylor", "Rachel Green", "Sam Anderson", "Tina Williams"
        ]

        skill_pools = {
            'backend': ['Python', 'Java', 'Node.js', 'C#', 'Go', 'Ruby', 'PHP', 'Scala'],
            'frontend': ['React', 'Angular', 'Vue.js', 'JavaScript', 'TypeScript', 'HTML', 'CSS', 'jQuery'],
            'mobile': ['React Native', 'Flutter', 'Swift', 'Kotlin', 'Android', 'iOS'],
            'data': ['pandas', 'numpy', 'scikit-learn', 'TensorFlow', 'PyTorch', 'SQL', 'R', 'Tableau'],
            'cloud': ['AWS', 'Azure', 'GCP', 'Docker', 'Kubernetes', 'Terraform'],
            'database': ['PostgreSQL', 'MongoDB', 'MySQL', 'Redis', 'Elasticsearch'],
            'devops': ['Jenkins', 'GitLab CI', 'Ansible', 'Prometheus', 'Grafana']
        }

        locations = [
            "San Francisco, CA", "New York, NY", "Seattle, WA", "Austin, TX", "Boston, MA",
            "Los Angeles, CA", "Chicago, IL", "Denver, CO", "Atlanta, GA", "Remote"
        ]

        industries = [
            "Technology", "Healthcare", "Finance", "E-commerce", "Consulting",
            "Manufacturing", "Education", "Media", "Gaming", "Fintech"
        ]

        for i in range(count):
            # Select random profile type
            profile_type = random.choice(['backend', 'frontend', 'fullstack', 'data', 'devops', 'mobile'])

            # Generate skills based on profile
            skills = []
            if profile_type == 'fullstack':
                skills.extend(random.sample(skill_pools['backend'], 2))
                skills.extend(random.sample(skill_pools['frontend'], 2))
                skills.extend(random.sample(skill_pools['database'], 1))
            else:
                primary_skills = skill_pools.get(profile_type, skill_pools['backend'])
                skills.extend(random.sample(primary_skills, min(4, len(primary_skills))))

            # Add some cross-domain skills
            for pool_name, pool_skills in skill_pools.items():
                if pool_name != profile_type and random.random() < 0.3:
                    skills.extend(random.sample(pool_skills, 1))

            # Generate experience level
            years_experience = random.randint(1, 15)
            if years_experience <= 2:
                level = "Junior"
            elif years_experience <= 5:
                level = "Mid-level"
            elif years_experience <= 10:
                level = "Senior"
            else:
                level = "Lead"

            # Generate resume data
            name = names[i] if i < len(names) else f"Candidate {i+1}"
            resume_data = {
                'resume_id': f"resume_{uuid.uuid4().hex[:8]}",
                'name': name,
                'email': f"{name.lower().replace(' ', '.')}@email.com",
                'phone': f"+1-555-{random.randint(100, 999)}-{random.randint(1000, 9999)}",
                'location': random.choice(locations),
                'years_experience': years_experience,
                'skills': list(set(skills)),  # Remove duplicates
                'summary': self._generate_summary(profile_type, level, years_experience, skills[:3]),
                'education': f"{random.choice(['Bachelor', 'Master'])} in {random.choice(['Computer Science', 'Engineering', 'Mathematics', 'Information Systems'])}",
                'desired_salary': random.randint(60000, 200000),
                'availability': random.choice(['Immediate', '2 weeks', '1 month']),
            }

            # Add industry experience
            resume_data['industry_experience'] = random.sample(industries, random.randint(1, 3))

            try:
                resume = ResumeModel(**resume_data)
                resumes.append(resume)
                logger.debug(f"Generated resume: {name} ({profile_type}, {years_experience} years)")
            except Exception as e:
                logger.error(f"Failed to create resume {i}: {str(e)}")

        return resumes

    def generate_sample_jobs(self, count: int = 15) -> List[JobModel]:
        """Generate sample job postings"""
        jobs = []

        job_titles = [
            "Software Engineer", "Frontend Developer", "Backend Developer", "Full Stack Developer",
            "Data Scientist", "DevOps Engineer", "Mobile Developer", "Senior Python Developer",
            "React Developer", "Machine Learning Engineer", "Cloud Architect", "Product Manager",
            "Technical Lead", "Principal Engineer", "Site Reliability Engineer"
        ]

        companies = [
            "TechCorp Inc", "InnovateLabs", "DataFlow Systems", "CloudFirst Solutions", "NextGen Tech",
            "ScaleUp Ventures", "DigitalEdge Co", "SmartSolutions Inc", "FutureWorks Ltd", "AgileMinds Corp",
            "DevCentric Inc", "CodeCraft Solutions", "TechPioneer Ltd", "InnovateNow Corp", "ByteForge Inc"
        ]

        for i in range(count):
            title = random.choice(job_titles)
            company = companies[i] if i < len(companies) else f"Company {i+1}"

            # Determine job level and requirements
            if "Senior" in title or "Principal" in title or "Lead" in title:
                min_years = random.randint(5, 8)
                preferred_years = min_years + 3
                salary_min = random.randint(120000, 160000)
                salary_max = salary_min + random.randint(40000, 80000)
            elif "Junior" in title or title.startswith("Entry"):
                min_years = 0
                preferred_years = 2
                salary_min = random.randint(60000, 80000)
                salary_max = salary_min + random.randint(20000, 40000)
            else:
                min_years = random.randint(2, 5)
                preferred_years = min_years + 2
                salary_min = random.randint(90000, 130000)
                salary_max = salary_min + random.randint(30000, 60000)

            # Generate required skills based on job title
            required_skills = self._generate_job_skills(title)

            # Generate job data
            job_data = {
                'job_id': f"job_{uuid.uuid4().hex[:8]}",
                'title': title,
                'company': company,
                'location': random.choice([
                    "San Francisco, CA", "New York, NY", "Seattle, WA", "Austin, TX",
                    "Remote", "Boston, MA", "Los Angeles, CA", "Chicago, IL"
                ]),
                'employment_type': random.choice(['Full-time', 'Contract', 'Contract-to-hire']),
                'experience_level': self._determine_experience_level(min_years),
                'min_years_experience': min_years,
                'preferred_years_experience': preferred_years,
                'required_skills': required_skills,
                'preferred_skills': self._generate_preferred_skills(required_skills),
                'salary_min': salary_min,
                'salary_max': salary_max,
                'description': self._generate_job_description(title, company, required_skills, min_years),
                'benefits': random.sample([
                    "Health insurance", "Dental insurance", "401k matching", "Flexible PTO",
                    "Remote work", "Stock options", "Learning budget", "Gym membership"
                ], random.randint(3, 6)),
                'industry': random.choice([
                    "Technology", "Fintech", "Healthcare Tech", "E-commerce", "SaaS",
                    "Gaming", "Social Media", "Cloud Services", "AI/ML", "Cybersecurity"
                ]),
                'posted_date': (datetime.now() - timedelta(days=random.randint(1, 30))).isoformat(),
            }

            try:
                job = JobModel(**job_data)
                jobs.append(job)
                logger.debug(f"Generated job: {title} at {company} ({min_years}+ years)")
            except Exception as e:
                logger.error(f"Failed to create job {i}: {str(e)}")

        return jobs

    def _generate_summary(self, profile_type: str, level: str, years: int, top_skills: List[str]) -> str:
        """Generate a professional summary"""
        summaries = {
            'backend': f"{level} Backend Developer with {years} years of experience building scalable server-side applications. "
                      f"Proficient in {', '.join(top_skills)} with expertise in API design, database optimization, and microservices architecture.",

            'frontend': f"Passionate {level} Frontend Developer with {years} years creating engaging user interfaces. "
                       f"Expert in {', '.join(top_skills)} with strong focus on responsive design, performance optimization, and user experience.",

            'fullstack': f"Versatile {level} Full Stack Developer with {years} years building end-to-end web applications. "
                        f"Strong foundation in {', '.join(top_skills)} covering both frontend and backend development.",

            'data': f"Results-driven {level} Data Scientist with {years} years extracting insights from complex datasets. "
                   f"Skilled in {', '.join(top_skills)} with experience in machine learning, statistical analysis, and data visualization.",

            'devops': f"Experienced {level} DevOps Engineer with {years} years automating deployment pipelines and infrastructure. "
                     f"Expert in {', '.join(top_skills)} focusing on CI/CD, containerization, and cloud platforms.",

            'mobile': f"Innovative {level} Mobile Developer with {years} years creating native and cross-platform applications. "
                     f"Proficient in {', '.join(top_skills)} with focus on performance, user experience, and app store optimization."
        }

        return summaries.get(profile_type, f"{level} Software Developer with {years} years of experience in {', '.join(top_skills)}.")

    def _generate_job_skills(self, title: str) -> List[str]:
        """Generate required skills based on job title"""
        title_lower = title.lower()

        skill_mapping = {
            'backend': ['Python', 'Java', 'SQL', 'REST APIs', 'Git'],
            'frontend': ['JavaScript', 'React', 'HTML', 'CSS', 'Git'],
            'fullstack': ['JavaScript', 'Python', 'React', 'Node.js', 'SQL'],
            'data': ['Python', 'SQL', 'pandas', 'scikit-learn', 'Statistics'],
            'devops': ['Docker', 'AWS', 'Jenkins', 'Linux', 'Git'],
            'mobile': ['React Native', 'JavaScript', 'API Integration', 'Git'],
            'cloud': ['AWS', 'Docker', 'Kubernetes', 'Terraform', 'Linux'],
            'machine learning': ['Python', 'TensorFlow', 'scikit-learn', 'pandas', 'Statistics']
        }

        # Determine skills based on keywords in title
        for keyword, skills in skill_mapping.items():
            if keyword in title_lower:
                return skills

        # Default to backend skills
        return skill_mapping['backend']

    def _generate_preferred_skills(self, required_skills: List[str]) -> List[str]:
        """Generate preferred skills that complement required skills"""
        all_skills = [
            'Agile', 'Scrum', 'Unit Testing', 'Code Review', 'Performance Optimization',
            'Security', 'Microservices', 'GraphQL', 'NoSQL', 'Redis', 'Elasticsearch',
            'TypeScript', 'Angular', 'Vue.js', 'MongoDB', 'PostgreSQL'
        ]

        # Filter out skills already in required
        available_skills = [skill for skill in all_skills if skill not in required_skills]

        # Return 2-4 additional skills
        return random.sample(available_skills, min(random.randint(2, 4), len(available_skills)))

    def _determine_experience_level(self, min_years: int) -> str:
        """Determine experience level based on minimum years"""
        if min_years == 0:
            return "Entry Level"
        elif min_years <= 2:
            return "Junior"
        elif min_years <= 5:
            return "Mid Level"
        elif min_years <= 8:
            return "Senior"
        else:
            return "Lead/Principal"

    def _generate_job_description(self, title: str, company: str, skills: List[str], min_years: int) -> str:
        """Generate a job description"""
        return f"""We are seeking a talented {title} to join our growing team at {company}.

Key Responsibilities:
• Design and develop high-quality software solutions
• Collaborate with cross-functional teams to deliver features
• Write clean, maintainable, and testable code
• Participate in code reviews and technical discussions
• Contribute to architectural decisions and best practices

Required Qualifications:
• {min_years}+ years of professional software development experience
• Strong proficiency in {', '.join(skills[:3])}
• Experience with version control systems (Git)
• Excellent problem-solving and communication skills
• Bachelor's degree in Computer Science or related field (or equivalent experience)

What We Offer:
• Competitive salary and equity package
• Comprehensive health, dental, and vision insurance
• Flexible work arrangements and unlimited PTO
• Professional development opportunities
• Collaborative and innovative work environment

Join us in building the future of technology!"""

    def populate_sample_data(self, resumes_count: int = 20, jobs_count: int = 15) -> Dict[str, Any]:
        """Populate the database with sample data"""
        logger.info(f"Generating {resumes_count} sample resumes and {jobs_count} sample jobs...")

        # Generate data
        resumes = self.generate_sample_resumes(resumes_count)
        jobs = self.generate_sample_jobs(jobs_count)

        # Store in database
        resume_success = 0
        job_success = 0

        for resume in resumes:
            if self.data_manager.create_resume(resume):
                resume_success += 1

        for job in jobs:
            if self.data_manager.create_job(job):
                job_success += 1

        result = {
            "resumes_generated": len(resumes),
            "resumes_saved": resume_success,
            "jobs_generated": len(jobs),
            "jobs_saved": job_success,
            "sample_resume_ids": [r.resume_id for r in resumes[:5]],
            "sample_job_ids": [j.job_id for j in jobs[:5]]
        }

        logger.info(f"Sample data generated: {resume_success}/{len(resumes)} resumes, {job_success}/{len(jobs)} jobs saved")

        return result

def generate_sample_data(resumes_count: int = 20, jobs_count: int = 15) -> Dict[str, Any]:
    """Convenience function to generate sample data"""
    generator = SampleDataGenerator()
    return generator.populate_sample_data(resumes_count, jobs_count)