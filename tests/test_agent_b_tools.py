"""
[ZH] Agent B 工具函数单元测试 / [EN] Unit tests for Agent B tool functions

Run with: pytest tests/test_agent_b_tools.py -v
"""
import sys
import os
import pytest

# [ZH] 把 agent_b_cost 加进路径 / [EN] Add agent_b_cost to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "agent_b_cost"))

from tools import (
    parse_salary,
    clean_city_name,
    get_cost_of_living,
    CITY_COST_DATA,
    FALLBACK_CITIES,
)


# ==========================================
# parse_salary tests
# ==========================================

class TestParseSalary:
    @pytest.mark.parametrize("salary, period, low, high", [
        ("$40/hour", "hourly", 6933, 6933),
        ("$22.50 / HOUR", "hourly", 3900, 3900),
        ("$40 an hour", "hourly", 6933, 6933),
        ("$30 (hourly)", "hourly", 5200, 5200),
        ("Hourly rate: $30", "hourly", 5200, 5200),
        ("$25 hourly (paid weekly)", "hourly", 4333, 4333),
        ("$25/hr for the summer", "hourly", 4333, 4333),
        ("20 - $25/hr", "hourly", 3467, 4333),
        ("25–35 an hour", "hourly", 4333, 6067),
        ("$30/hr. - $35/hr.", "hourly", 5200, 6067),
        ("$30 hourly - $40 hourly", "hourly", 5200, 6933),
        ("$900 to $1,200 per week", "weekly", 3900, 5200),
        ("$5,000/month", "monthly", 5000, 5000),
        ("Monthly $5000—$5500", "monthly", 5000, 5500),
        ("Monthly stipend: $5,000 + annual bonus", "monthly", 5000, 5000),
        ("$60,000 per annum", "annual", 5000, 5000),
        ("$80-100k", "annual", 6667, 8333),
        ("$80,000 - $100k", "annual", 6667, 8333),
        ("$80K – $100K annually", "annual", 6667, 8333),
        ("USD80K-100K/year", "annual", 6667, 8333),
        ("Monthly stipend: US $24,000", "monthly", 24000, 24000),
        ("$80,000 USD - $100,000 USD", "annual", 6667, 8333),
        ("$80,000 - 100,000 DOE", "annual", 6667, 8333),
        ("$80,000, paid weekly", "annual", 6667, 6667),
        ("$24k-$28k plus monthly commission", "annual", 2000, 2333),
        ("Annual salary: $24,000 (paid once a month)", "annual", 2000, 2000),
    ])
    def test_salary_units_and_limits(self, salary, period, low, high):
        result = parse_salary(salary)
        assert (result["type"], result["min"], result["max"]) == (period, low, high)

    @pytest.mark.parametrize("salary", [
        "Competitive, DOE", "40 hours per week", "$9,999", "401(k) match, $60,000 / yr",
        "$30/hr, 40 hrs/week", "$25/hr - 40 hrs/week", "$80k - 40 hours/week", "Hourly: $20-25 hr",
        "$25/hr - 2nd shift", "$25/hr - $250 bonus", "Hourly: $45 - $250 bonus", "$80k-$100k + 10% bonus",
        "$45/hr ($93,600 annually)",
        "$900/week - $4,000/month", "$900/week - $4,000 bonus", "Weekly: $900 - $1,000/month", "$30,000/project",
        "$2,000 bi-weekly", "Bi-weekly pay: $2,000",
        "Weekly: $80,000", "$5/hr", "$100k - $80k", "$80k-100",
    ])
    def test_unclear_salary_is_not_guessed(self, salary):
        assert parse_salary(salary) == {"min": None, "max": None, "type": "not_specified"}

    def test_hourly_range(self):
        result = parse_salary("$30 - $35/hr")
        assert result["type"] == "hourly"
        # [ZH] 30/hr × 40h × 52 / 12 = 5200 / [EN] same
        assert result["min"] == 5200
        assert result["max"] == round(35 * 40 * 52 / 12)

    def test_annual_range_k(self):
        result = parse_salary("$80k - $100k")
        assert result["type"] == "annual"
        assert result["min"] == round(80000 / 12)
        assert result["max"] == round(100000 / 12)

    def test_annual_range_full(self):
        result = parse_salary("$80,000 - $100,000")
        assert result["type"] == "annual"
        assert result["min"] == round(80000 / 12)

    def test_not_specified(self):
        result = parse_salary("Not Specified")
        assert result["type"] == "not_specified"
        assert result["min"] is None
        assert result["max"] is None

    def test_empty_string(self):
        result = parse_salary("")
        assert result["type"] == "not_specified"

    def test_single_number(self):
        result = parse_salary("$50/hr")
        assert result["type"] == "hourly"
        assert result["min"] == result["max"]

    def test_per_hour_variant(self):
        result = parse_salary("$25 per hour")
        assert result["type"] == "hourly"


# ==========================================
# clean_city_name tests
# ==========================================

class TestCleanCityName:
    def test_greater_prefix(self):
        assert clean_city_name("Greater Boston Area") == "Boston"

    def test_state_suffix(self):
        assert clean_city_name("Boston, MA") == "Boston"

    def test_already_clean(self):
        assert clean_city_name("New York") == "New York"

    def test_combined(self):
        assert clean_city_name("Greater Los Angeles Area") == "Los Angeles"

    def test_empty(self):
        assert clean_city_name("") == "Boston"

    def test_none(self):
        assert clean_city_name(None) == "Boston"

    def test_whitespace(self):
        assert clean_city_name("  Boston  ") == "Boston"


# ==========================================
# get_cost_of_living tests
# ==========================================

class TestGetCostOfLiving:
    @pytest.mark.parametrize("location, city", [
        ("new york", "New York"), ("NYC", "New York"),
        ("New York City", "New York"), ("new york, ny", "New York"),
        ("New York, New York", "New York"), ("Seattle, Washington", "Seattle"),
        ("Seattle, WA, USA", "Seattle"), ("San Francisco Bay Area", "San Francisco"),
        ("Washington, D.C.", "Washington"), ("washington", "Washington"),
        ("Seattle WA USA", "Seattle"), ("Seattle Washington", "Seattle"),
        ("Boston, MA 02110", "Boston"), ("Boston (Hybrid)", "Boston"),
        ("Austin (+2 others)", "Austin"), ("Remote - Austin, TX", "Austin"),
    ])
    def test_city_variants(self, location, city):
        assert clean_city_name(location) == city
        result = get_cost_of_living(location)
        assert result["city"] == city
        assert result["city_note"] is None
        assert result["rent_min"] == CITY_COST_DATA[city]["rent_min"]

    @pytest.mark.parametrize("location, note", [
        ("Santa Fe, NM", "No data found for Santa Fe. Showing Boston data instead."),
        ("Berkeley CA", "No data found for Berkeley. Showing San Francisco data instead."),
        ("Portland, ME", "No data found for Portland, ME. Showing Boston data instead."),
        ("Portland (ME, Hybrid)", "No data found for Portland ME. Showing Boston data instead."),
        ("Remote", "No data found for Remote. Showing Boston data instead."),
        ("Austin, Minnesota, USA", "No data found for Austin, Minnesota. Showing Boston data instead."),
        ("San Diego, Carabobo", "No data found for San Diego, Carabobo. Showing Boston data instead."),
    ])
    def test_unknown_city_is_named(self, location, note):
        result = get_cost_of_living(location)
        assert result["city_note"] == note
        assert f"Showing {result['city']} data" in note
        assert result["rent_min"] == CITY_COST_DATA[result["city"]]["rent_min"]

    def test_known_city(self):
        result = get_cost_of_living("Boston")
        assert result["city"] == "Boston"
        assert result["rent_min"] == 2000
        assert result["source"] == "built-in data"
        assert result["city_note"] is None

    def test_unknown_city_falls_back(self):
        result = get_cost_of_living("Providence")
        assert result["city"] == "Boston"
        assert "Providence" in result["city_note"]

    def test_default_fallback(self):
        result = get_cost_of_living("Random City Nowhere")
        assert result["city"] == "Boston"  # default fallback
        assert result["city_note"] is not None

    def test_dirty_city_name(self):
        result = get_cost_of_living("Greater Seattle Area")
        assert result["city"] == "Seattle"

    def test_all_cities_have_required_fields(self):
        """[ZH] 验证所有内置城市数据完整 / [EN] Verify all built-in cities have required fields."""
        required = {"rent_min", "rent_max", "food", "commute", "necessities"}
        for city, data in CITY_COST_DATA.items():
            assert required.issubset(data.keys()), f"{city} missing fields"
            assert data["rent_min"] < data["rent_max"], f"{city} rent_min >= rent_max"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
