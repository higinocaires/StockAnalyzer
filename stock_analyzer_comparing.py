import pandas as pd

# Define sector-specific thresholds
SECTOR_THRESHOLDS = {
    "Technology": {"P/E_MAX": 30, "ROE_MIN": 15, "D/E_MAX": 1.5, "REV_GROWTH_MIN": 15, "RSI_MAX": 30},
    "Healthcare": {"P/E_MAX": 25, "ROE_MIN": 10, "D/E_MAX": 2.0, "REV_GROWTH_MIN": 10, "RSI_MAX": 30},
    "Utilities": {"P/E_MAX": 20, "ROE_MIN": 5, "D/E_MAX": 2.0, "REV_GROWTH_MIN": 5, "RSI_MAX": 30},
    "Default": {"P/E_MAX": 20, "ROE_MIN": 10, "D/E_MAX": 1.0, "REV_GROWTH_MIN": 10, "RSI_MAX": 30},
}

def get_sector_thresholds(sector):
    """
    Retrieve thresholds for the given sector, or return default thresholds if sector is not found.
    """
    return SECTOR_THRESHOLDS.get(sector, SECTOR_THRESHOLDS["Default"])

def analyze_processed_data(input_file="processed_nasdaq_stock_data.csv", output_file="filtered_stocks_nasdaq.txt"):
    try:
        # Load the processed stock data
        df = pd.read_csv(input_file)
        
        # Prepare to store filtered results
        filtered_results = []

        for _, row in df.iterrows():
            sector = row.get("Sector", "Default")
            thresholds = get_sector_thresholds(sector)
            failed_criteria = []

            # Check each criterion
            if row["P/E Ratio"] > thresholds["P/E_MAX"]:
                failed_criteria.append(f"P/E Ratio (Value: {row['P/E Ratio']}, Threshold: {thresholds['P/E_MAX']})")
            if row["ROE (%)"] < thresholds["ROE_MIN"]:
                failed_criteria.append(f"ROE (Value: {row['ROE (%)']}, Threshold: {thresholds['ROE_MIN']}%)")
            if row["Debt-to-Equity Ratio"] > thresholds["D/E_MAX"]:
                failed_criteria.append(f"Debt-to-Equity (Value: {row['Debt-to-Equity Ratio']}, Threshold: {thresholds['D/E_MAX']})")
            if row["Revenue Growth (%)"] < thresholds["REV_GROWTH_MIN"]:
                failed_criteria.append(f"Revenue Growth (Value: {row['Revenue Growth (%)']}, Threshold: {thresholds['REV_GROWTH_MIN']}%)")
            if row["RSI"] >= thresholds["RSI_MAX"]:
                failed_criteria.append(f"RSI (Value: {row['RSI']}, Threshold: <{thresholds['RSI_MAX']})")

            # Include stocks that fail up to two criteria
            if len(failed_criteria) <= 2:
                filtered_results.append({
                    "Ticker": row["Ticker"],
                    "Price": row["Price"],
                    "Sector": sector,
                    "Failed Criteria": failed_criteria
                })

        # Save filtered results to a text file
        with open(output_file, "w") as file:
            for result in filtered_results:
                file.write(f"Ticker: {result['Ticker']} ({result['Price']})\n")
                file.write(f"  Sector: {result['Sector']}\n")
                if result["Failed Criteria"]:
                    file.write("  Missed Criteria:\n")
                    for criteria in result["Failed Criteria"]:
                        file.write(f"    - {criteria}\n")
                file.write("\n")
        
        print(f"Filtered results saved to {output_file}.")

    except Exception as e:
        print(f"Error analyzing data: {e}")

if __name__ == "__main__":
    analyze_processed_data()
