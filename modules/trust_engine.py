def evaluate_object(obj):

    # Read the four trust signals
    confidence = obj["classification_confidence"]
    geometry = obj["geometric_fit"]
    coverage = obj["surface_coverage"]
    occlusion = obj["occlusion"]

    # Store each signal separately
    signals = {
        "Classification Confidence": confidence,
        "Geometric Fit Quality": geometry,
        "Surface Coverage": coverage,
        "Occlusion": occlusion
    }

    # Apply verification rules
    if confidence < 0.50 or geometry < 0.50:
        decision = "FLAGGED"

    elif coverage < 0.50 or occlusion > 0.50:
        decision = "REVIEW"

    elif confidence < 0.70 or geometry < 0.70:
        decision = "REVIEW"

    else:
        decision = "APPROVED"

    # Explain the decision
    reasons = []

    if confidence < 0.70:
        reasons.append("Low classification confidence")

    if geometry < 0.70:
        reasons.append("Poor geometric fit")

    if coverage < 0.50:
        reasons.append("Low surface coverage")

    if occlusion > 0.50:
        reasons.append("High object occlusion")

    if not reasons:
        reasons.append("All trust checks passed")

    return {
        "id": obj["id"],
        "type": obj["type"],
        "signals": signals,
        "decision": decision,
        "reasons": reasons
    }


def evaluate_all(objects):

    results = []

    for obj in objects:
        result = evaluate_object(obj)
        results.append(result)

    return results