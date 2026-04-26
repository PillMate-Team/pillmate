from api_services import analyze_interactions


if __name__ == "__main__":
    result = analyze_interactions(user_id="test_user")
    print(result.ai_report)
