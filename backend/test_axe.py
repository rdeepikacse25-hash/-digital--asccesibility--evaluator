from axe_scanner import run_axe_scan


url = "https://example.com"

print("Starting accessibility scan...")
print("Website:", url)
print("-" * 60)

result = run_axe_scan(url)

if "error" in result:

    print("Scan failed.")
    print("Error:", result["error"])

else:

    violations = result.get("violations", [])
    passes = result.get("passes", [])
    incomplete = result.get("incomplete", [])

    print("Scan completed successfully!")
    print("-" * 60)

    print("Violations:", len(violations))
    print("Passes:", len(passes))
    print("Incomplete:", len(incomplete))

    print("-" * 60)

    print("\nACCESSIBILITY VIOLATIONS\n")

    for index, violation in enumerate(
        violations,
        start=1
    ):

        print(f"{index}. {violation.get('id')}")

        print(
            "   Impact:",
            violation.get("impact")
        )

        print(
            "   Description:",
            violation.get("description")
        )

        print(
            "   Help:",
            violation.get("help")
        )

        print(
            "   Help URL:",
            violation.get("helpUrl")
        )

        print(
            "   Affected elements:",
            len(violation.get("nodes", []))
        )

        print()