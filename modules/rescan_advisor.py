def recommend_viewpoint(viewpoints):

    # Find the viewpoint with the highest coverage
    best_view = max(
        viewpoints,
        key=lambda view: view["coverage"]
    )

    # Prepare the recommendation
    return {
        "recommended_view": best_view["direction"],
        "expected_coverage": best_view["coverage"],
        "reason": (
            "This direction provides the highest "
            "estimated surface coverage."
        )
    }