import networkx as nx


def compare_connections(expected, reconstructed):

    # Create directed graphs
    expected_graph = nx.DiGraph()
    reconstructed_graph = nx.DiGraph()

    # Add expected connections
    expected_graph.add_edges_from(expected)

    # Add reconstructed connections
    reconstructed_graph.add_edges_from(reconstructed)

    # Find missing components
    missing_components = list(
        set(expected_graph.nodes) -
        set(reconstructed_graph.nodes)
    )

    # Find missing connections
    missing_connections = list(
        set(expected_graph.edges) -
        set(reconstructed_graph.edges)
    )

    # Find unexpected connections
    unexpected_connections = list(
        set(reconstructed_graph.edges) -
        set(expected_graph.edges)
    )

    return {
        "missing_components": sorted(missing_components),
        "missing_connections": sorted(missing_connections),
        "unexpected_connections": sorted(unexpected_connections),
        "status": (
            "MATCHED"
            if not missing_components
            and not missing_connections
            and not unexpected_connections
            else "MISMATCH FOUND"
        )
    }