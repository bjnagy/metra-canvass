Generates a report of all Metra stations in the Metra system, which members of the Illinois General Assembly represent or are adjacent to that station, how the adjacent Senators voted on the Spring 2025 transit bill (HB3438), and how high of a priority is that station for canvassing.

**How to use**:
- Clone repo to your local computer
- Install dependencies using requirements.txt or pyproject.toml
- Add LegiScan API key to "legiscan.txt"
    - Login into LegiScan account (or register if you don't have an account)
    - Navigate to https://legiscan.com/legiscan and copy your API key.
    - Create a file in the project root folder called "legiscan.txt"
    - Add the LegiScan API key (and nothing else) to legiscan.txt
- Run metra-canvass.py with "report" command to produce a csv report, "kml" to produce a map from a specified csv report, and "full" to run the report and kml creation process sequentially (note that in "full" the AHIL.kml file will also need to be converted to GeoJSON).

The report can be generated "flat" (each row represents one Metra station) or "normal" (each row represents a Metra station and Illinois General Assembly member who represents or is adjacent). It can be transformed into a KML file that can be uploaded to Google MyMaps or other mapping software.

Source file for district boundaries comes from https://www.google.com/maps/d/u/0/viewer?mid=1KgRHPaxKePW-7Xxw_NhTb6DbDmxbVK8&ll=41.83120384705617%2C-87.80005700000001&z=13

Source file for Illinois town boundaries comes from IDOT

**Example map**: https://www.google.com/maps/d/u/0/edit?mid=1fJj0h5Q4CVIM7OWkMJto-Vx8nkf7IEs&ll=42.00153229268626%2C-88.08259&z=10
