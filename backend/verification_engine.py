from news_detector import predict_news
from realtime_checker import search_related_news
from evidence_checker import compare_evidence


def determine_final_verdict(ml_result, evidence_result, search_status):
    ml_prediction = ml_result.get("prediction", "Unknown")
    related_count = evidence_result.get("related_articles", 0)
    outdated_count = evidence_result.get("outdated_matches_count", 0)
    is_today = evidence_result.get("is_today_claim", False)
    supporting = evidence_result.get("supporting_evidence", [])

    max_similarity = 0
    for item in supporting:
        sim = item.get("similarity", 0)
        if sim > max_similarity:
            max_similarity = sim

    debunk_count = evidence_result.get("debunking_count", 0)
    recent_count = evidence_result.get("recent_supporting_count", 0)

    # 1. Fact-checkers / hoax reports on this topic outweigh everything
    if debunk_count >= 1 and debunk_count >= related_count:
        top = evidence_result["debunking_evidence"][0]
        return {
            "final_prediction": "Fake News",
            "decision_basis": "Debunked by Fact-Check / News Sources",
            "confidence_note": (
                f"Found {debunk_count} report(s) calling this claim fake, "
                f"false or a hoax (e.g. {top.get('source') or top.get('source_domain')})."
            )
        }

    # 2. Claim has a specific number/date that no matching source confirms:
    #    the topic is real, but the detail is unproven (e.g. wrong birthday)
    claim_details = evidence_result.get("claim_details", [])
    if (
        claim_details
        and related_count >= 1
        and evidence_result.get("detail_confirmed_count", 0) == 0
    ):
        return {
            "final_prediction": "Unverified / Likely False Detail",
            "decision_basis": "Topic Found, Specific Detail Not Confirmed",
            "confidence_note": (
                f"Found {related_count} report(s) about this topic, but none "
                f"confirm the detail(s): {', '.join(claim_details)}. "
                "Check the exact date/number in a trusted source."
            )
        }

    # 3. Real only with solid corroboration: 2+ matching sources,
    #    or one strong match that the ML model also agrees with
    strong = related_count >= 2 or (
        related_count == 1
        and max_similarity >= 30
        and ml_prediction != "Fake News"
    )
    if strong:
        if recent_count >= 1:
            note = (
                f"Matched {related_count} news report(s), {recent_count} from "
                f"the last 30 days (top similarity: {max_similarity}%)."
            )
            basis = "Verified by Recent News Sources + ML Model"
        else:
            note = (
                f"Matched {related_count} older news report(s) "
                f"(top similarity: {max_similarity}%). No recent coverage - "
                "this may be old news being reshared."
            )
            basis = "Matches Older News Reports Only"
        return {
            "final_prediction": "Real News",
            "decision_basis": basis,
            "confidence_note": note,
        }

    if related_count >= 1:
        return {
            "final_prediction": "Unverified",
            "decision_basis": "Weak News Match",
            "confidence_note": (
                f"Only {related_count} loosely matching report(s) "
                f"(top similarity: {max_similarity}%); not enough to confirm. "
                f"ML model says: {ml_prediction}."
            )
        }

    if is_today and outdated_count > 0:
        return {
            "final_prediction": "Fake / Not Today's News",
            "decision_basis": "Only Older Articles Found (Not From Today)",
            "confidence_note": (
                f"Found {outdated_count} older article(s) on this topic, "
                "but no recent report confirms this happened today."
            )
        }

    if search_status == "success":
        if ml_prediction == "Fake News":
            return {
                "final_prediction": "Fake News",
                "decision_basis": "ML Model + No Recent News Corroboration",
                "confidence_note": (
                    "No matching recent news found and ML model flagged as Fake."
                )
            }
        return {
            "final_prediction": "Unverified / Fake News",
            "decision_basis": "No Recent News Match Found",
            "confidence_note": (
                "No recent news reports matched this headline/text."
            )
        }

    return {
        "final_prediction": ml_prediction,
        "decision_basis": "ML Model Only (Live Search Unavailable)",
        "confidence_note": (
            "Live search unavailable; using trained ML model only."
        )
    }


def verify_news(title, article_text=""):

    # Step 1: Validate input
    if not isinstance(title, str) or not title.strip():
        return {
            "status": "error",
            "message": "Please provide a valid news headline."
        }

    if not isinstance(article_text, str):
        article_text = ""

    title = title.strip()
    article_text = article_text.strip()

    # Use headline and article together for ML prediction
    news_text = title
    if article_text:
        news_text = title + "\n" + article_text

    # Step 2: ML model prediction
    try:
        ml_result = predict_news(news_text)
    except Exception as error:
        return {
            "status": "error",
            "message": "ML prediction failed: " + str(error)
        }

    # Step 3: Search for recent related news
    try:
        search_result = search_related_news(title, max_results=5)
    except Exception as error:
        search_result = {
            "status": "unavailable",
            "provider": None,
            "query": title,
            "articles": [],
            "message": str(error)
        }

    # Step 4: Compare search results with original news
    articles = search_result.get("articles", [])
    search_status = search_result.get("status", "unavailable")

    evidence_result = compare_evidence(
        title,
        article_text,
        articles
    )

    # Step 5: Combine ML + Evidence into final verdict
    verdict = determine_final_verdict(
        ml_result,
        evidence_result,
        search_status
    )

    # Step 6: Prepare combined result
    return {
        "status": "success",
        "title": title,
        "final_prediction": verdict["final_prediction"],
        "decision_basis": verdict["decision_basis"],
        "confidence_note": verdict["confidence_note"],
        "ml_prediction": ml_result,
        "realtime_search": {
            "status": search_status,
            "provider": search_result.get("provider"),
            "total_results": len(articles)
        },
        "evidence_comparison": evidence_result,
        "verification_note": (
            "Combined AI classification with real-time news search. "
            "Always review original sources before sharing."
        )
    }


# Step 7: Integration test
if __name__ == "__main__":

    test_title = (
        "Railway Board Clears Rs 383 Crore "
        "Vande Bharat Maintenance Depot"
    )

    test_article = """
    The Railway Board has approved a Vande Bharat
    train maintenance depot at Tatanagar.
    The project is expected to cost approximately
    383 crore rupees.
    """

    print("\nAI NEWS VERIFICATION SYSTEM")
    print("================================")

    result = verify_news(test_title, test_article)

    if result["status"] == "success":

        print("\nFINAL VERDICT:", result["final_prediction"])
        print("BASIS:", result["decision_basis"])
        print("NOTE:", result["confidence_note"])

        print("\nML PREDICTION")
        print("--------------------------------")
        print(result["ml_prediction"])

        print("\nREAL-TIME SEARCH")
        print("--------------------------------")
        print("Status:", result["realtime_search"]["status"])
        print("Provider:", result["realtime_search"]["provider"])
        print("Results:", result["realtime_search"]["total_results"])

        print("\nEVIDENCE COMPARISON")
        print("--------------------------------")
        evidence = result["evidence_comparison"]

        print("Total Unique Articles:", evidence["total_articles"])
        print("Related Articles:", evidence["related_articles"])
        print("Unrelated Articles:", evidence["unrelated_articles"])

        for article in evidence["supporting_evidence"]:
            print("\nRelated Article:", article["title"])
            print("Source:", article["source"])
            print("Domain:", article["source_domain"])
            print("Similarity:", article["similarity"], "%")
            print("Date Status:", article["date_status"])

        print("\nVERIFICATION NOTE")
        print("--------------------------------")
        print(result["verification_note"])

    else:
        print("Error:", result["message"])