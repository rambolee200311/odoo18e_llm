try:
    import artifact_tool
    print("artifact_tool available")
except Exception as e:
    print(type(e).__name__, str(e))
