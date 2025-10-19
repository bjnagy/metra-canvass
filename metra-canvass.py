#assistance: https://gis.stackexchange.com/questions/427434/query-feature-service-on-esri-arcgis-rest-api-with-python-requests

import kml2geojson
import json
import sys
import os
from shapely import Point, Polygon, from_geojson
import requests
import pandas
from simplekml import Kml, Color
import matplotlib
import argparse


def sort_features(features):
    house = []
    senate = []
    for feature in features:
        if "NAMELSAD" in feature['properties']:
            if "State House" in feature['properties']['NAMELSAD']:
                house.append(feature)
            elif "State Senate" in feature['properties']['NAMELSAD']:
                senate.append(feature)
    return {'features': house}, {'features': senate}

def check_district(point, districtGeoJSON, expectedDistrictPropName):
    if 'features' in districtGeoJSON:
        for district in districtGeoJSON['features']:
            if expectedDistrictPropName in district['properties']:
                districtNum = district['properties'][expectedDistrictPropName]
                districtPoly = from_geojson(json.dumps(district['geometry']))
                if districtPoly.contains(point):
                    return districtNum
            else:
                #raise error
                print("error: expectedDistrictPropName not found")

    else:
        #raise error
        print("Error: 'features' not found")

def get_districts_by_town(townPoly, districtGeoJSON, expectedDistrictPropName):
    districts = []
    if 'features' in districtGeoJSON:
        for district in districtGeoJSON['features']:
            if expectedDistrictPropName in district['properties']:
                districtNum = district['properties'][expectedDistrictPropName]
                districtPoly = from_geojson(json.dumps(district['geometry']))
                if districtPoly.intersects(townPoly):
                    districts.append(districtNum)
            else:
                #raise error
                print("error: expectedDistrictPropName not found")
    return districts

def get_town_poly(towns, name):
    if name:
        for town in towns:
            if town['properties']['NAME'] == name.upper():
                return from_geojson(json.dumps(town['geometry']))

def get_member_name(district, chamber, peopledf):
    results = peopledf.loc[(peopledf['district'] == int(district)) & (peopledf['chamber'] == chamber), ['name', 'party']].iloc[-1]
    return results['name'], results['party']

def get_vote_tally(electeds, peopleVotesDf, voteTypes):
    results = peopleVotesDf.loc[(peopleVotesDf['vote_text'].isin(voteTypes)) & (peopleVotesDf['district'].isin(electeds))]
    return len(results)

def get_vote(districtNum, peopleVotesDf, chamber='Senate'):
    if not districtNum is None:
        results = peopleVotesDf.loc[(peopleVotesDf['district'] == int(districtNum)), ['vote_text']].iloc[-1] #(peopleVotesDf['chamber'] == chamber)
        return results['vote_text']
    else:
        return ""

def run_report(town_boundaries_path, district_boundaries_path, report_type='flat'):
    print(f"Generating {report_type} report from {town_boundaries_path}, {district_boundaries_path}...")

    #load API key
    with open("legiscan.txt", "r") as f:
        LEGISCAN_API_KEY = f.read()

    #get metra stations
    stations = requests.get('https://services3.arcgis.com/6LvtIYUSMXW8Tb6o/ArcGIS/rest/services/metra_stations_2018/FeatureServer/0/query?where=1%3D1&objectIds=&geometry=&geometryType=esriGeometryEnvelope&inSR=&spatialRel=esriSpatialRelIntersects&resultType=none&distance=0.0&units=esriSRUnit_Meter&relationParam=&returnGeodetic=false&outFields=*&returnGeometry=true&featureEncoding=esriDefault&multipatchOption=xyFootprint&maxAllowableOffset=&geometryPrecision=&outSR=&defaultSR=&datumTransformation=&applyVCSProjection=false&returnIdsOnly=false&returnUniqueIdsOnly=false&returnCountOnly=false&returnExtentOnly=false&returnQueryGeometry=false&returnDistinctValues=false&cacheHint=false&collation=&orderByFields=&groupByFieldsForStatistics=&outStatistics=&having=&resultOffset=&resultRecordCount=&returnZ=false&returnM=false&returnTrueCurves=false&returnExceededLimitFeatures=true&quantizationParameters=&sqlFormat=none&f=pgeojson&token=')
    
    #get IL GA members
    people = requests.get(f'https://api.legiscan.com/?key={LEGISCAN_API_KEY}&op=getSessionPeople&id=2176').json()['sessionpeople']['people']
    peopledf = pandas.json_normalize(people)
    peopledf['chamber'] = peopledf['district'].apply(lambda x: 'Senate' if 'SD-' in x else 'House')
    peopledf['district'] = peopledf['district'].apply(lambda x: int(x.replace('SD-', '')) if 'SD-' in x else int(x.replace('HD-', '')))

    #get IDOT town boundaries
    #'Illinois_Towns.geojson'
    with open(town_boundaries_path, 'r') as idotTowns:
        towns = json.load(idotTowns)['features']

    #get AHIL IL GA district boundaries
    #'output_0.geojson'
    with open(district_boundaries_path, 'r') as AHILmap:
        house, senate = sort_features(json.load(AHILmap)['features'])

    #get transit bill votes
    votes = requests.get(f"https://api.legiscan.com/?key={LEGISCAN_API_KEY}&op=getRollCall&id=1582793").json()['roll_call']['votes']
    votesdf = pandas.json_normalize(votes)
    peopleVotesDf = pandas.merge(peopledf, votesdf,how='left', on='people_id')
    peopleVotesDf = peopleVotesDf.loc[(peopleVotesDf['chamber'] == 'Senate')]
    tallyVoteType = ['Nay','NV']

    data = []
    for feature in stations.json()['features']:

        #if no address, then this is a planned station and doesn't exist yet
        if feature['properties']['ADDRESS'] is None:
            continue

        adjHouse = []
        adjSenate = []
        totalAdjacentSenate = 0
        totalAdjacentHouse = 0
        nonYesSenateVoteTally = 0
        priority = 0.0
        senatorVote = ""

        test_point = Point(feature['geometry']['coordinates'])
        houseNum = check_district(test_point, house, 'NAME') #District_N
        senateNum = check_district(test_point, senate, 'NAME')   #Dist_Num

        #station without district (e.g. Wisconsin station)
        if houseNum is None and senateNum is None:
            continue

        if feature['properties']['MUNI']:
            if "," in feature['properties']['MUNI']:
                for muni in feature['properties']['MUNI'].split(','):

                    #chicago is not a target and there are too many stations and adjacent districts  that the report becomes unwieldy
                    if "Chicago" not in muni:
                        townPoly = get_town_poly(towns, muni.strip())
                        adjHouse = [*adjHouse, *get_districts_by_town(townPoly, house, 'NAME')]
                        adjSenate = [*adjSenate, *get_districts_by_town(townPoly, senate, 'NAME')]

            #chicago is not a target and there are too many stations and adjacent districts that the report becomes unwieldy
            elif 'Chicago' not in feature['properties']['MUNI']:
                townPoly = get_town_poly(towns, feature['properties']['MUNI'])
                adjHouse = get_districts_by_town(townPoly, house, 'NAME')
                adjSenate = get_districts_by_town(townPoly, senate, 'NAME')

        station_dict = {
            "Line": feature['properties']['LINE'],
            "Station": feature['properties']['STANAME'],
            "Address": feature['properties']['ADDRESS'] + "\n" + feature['properties']['ADDRESS2'],
            "Municipality": feature['properties']['MUNI'],
            "County": feature['properties']['COUNTY'],
            "X-Coord": test_point.x,
            "Y-Coord": test_point.y,
            "GoogleMapsURL": feature['properties']['GOOGURL']
        }

        if not houseNum in adjHouse and houseNum != 0: adjHouse.append(houseNum)
        if not senateNum in adjSenate and senateNum != 0: adjSenate.append(senateNum)
        adjHouse = list(set(adjHouse))
        adjSenate = list(set(adjSenate))
        totalAdjacentHouse = len(adjHouse)
        totalAdjacentSenate =  len(adjSenate)
        senatorVote = get_vote(senateNum, peopleVotesDf)
        nonYesSenateVoteTally = get_vote_tally([int(item) for item in adjSenate if not item is None], peopleVotesDf, tallyVoteType)
        adjHouse.remove(houseNum)
        adjSenate.remove(senateNum)

        #calculate priority
        priority = ((nonYesSenateVoteTally / totalAdjacentSenate) * totalAdjacentHouse) + nonYesSenateVoteTally
        if senatorVote in tallyVoteType:
            priority = priority + 1

        station_ga_stats_dict = {
            "NonYesSenateVoteTally": nonYesSenateVoteTally,
            "TotalAdjacentSenate": totalAdjacentSenate,
            "TotalAdjacentHouse": totalAdjacentHouse,
            "AdjacentHouseDistricts": adjHouse,
            "AdjacentSenateDistricts": adjSenate,
            "Priority": priority,
        }

        if report_type == "normal":
            chamber = "House"
            for adjNum in adjHouse:
                representsStation = False
                name, party = get_member_name(adjNum, chamber, peopledf)
                member_dict = {
                    'Chamber': chamber,
                    'District': adjNum,
                    'Member': name,
                    'Party': party,
                    'RepresentsStation': representsStation,
                    'Vote': "",
                }
                data.append({**station_dict, **station_ga_stats_dict, **member_dict})

            name, party = get_member_name(houseNum, chamber, peopledf)
            member_dict = {
                'Chamber': chamber,
                'District': houseNum,
                'Member': name,
                'Party': party,
                'RepresentsStation': True,
                'Vote': "",
            }
            data.append({**station_dict, **station_ga_stats_dict, **member_dict})

            chamber = "Senate"
            for adjNum in adjSenate:
                name, party = get_member_name(adjNum, chamber, peopledf)
                member_dict = {
                    'Chamber': chamber,
                    'District': adjNum,
                    'Member': name,
                    'Party': party,
                    'RepresentsStation': False,
                    'Vote': get_vote(adjNum, peopleVotesDf),
                }
                data.append({**station_dict, **station_ga_stats_dict, **member_dict})
            name, party = get_member_name(senateNum, chamber, peopledf)
            member_dict = {
                'Chamber': chamber,
                'District': senateNum,
                'Member': name,
                'Party': party,
                'RepresentsStation': True,
                'Vote': senatorVote,
            }
            data.append({**station_dict, **station_ga_stats_dict, **member_dict})

        elif report_type == "flat":
            member_dict = {
                "HouseDistrict": houseNum,
                "SenateDistrict": senateNum,
                "SenatorVote": senatorVote,
            }
            data.append({**station_dict, **station_ga_stats_dict, **member_dict})

    #END
    df = pandas.json_normalize(data)

    if "AdjacentHouseDistricts" in df.columns:
        df['AdjacentHouseDistricts'] = df['AdjacentHouseDistricts'].apply(lambda x: ', '.join(x))
    if "AdjacentSenateDistricts" in df.columns:
        df['AdjacentSenateDistricts'] = df['AdjacentSenateDistricts'].apply(lambda x: ', '.join(x))

    df.to_csv(f"{report_type}.csv", index=False)
    return os.path.join(os.getcwd(), f"{report_type}.csv")

def get_heatmap_color(value, min, max, colormap_name='viridis', for_kml=True):
    if not (min <= value <= max):
        raise ValueError("Value must be within the specified range [min_val, max_val]")

    # Normalize the value to the range [0, 1]
    norm_value = (value - min) / (max - min)

    # Get the colormap
    cmap = matplotlib.colormaps[colormap_name]

    # Get the color from the colormap
    rgba = cmap(norm_value)

    #return rgba
    if for_kml:
        return f'{int(rgba[3] * 255):02x}{int(rgba[2] * 255):02x}{int(rgba[1] * 255):02x}{int(rgba[0] * 255):02x}'
    else:
        return matplotlib.colors.to_hex(rgba, keep_alpha=True)

def create_kml(csv_report_path):
    print(f"Creating KML from {csv_report_path}...")
    csv_name = os.path.splitext(os.path.basename(csv_report_path))[0]
    df = pandas.read_csv(csv_report_path)
    df = df.sort_values(by='Priority', ascending=False)
    maxPriority = df['Priority'].max()
    minPriority = df['Priority'].min()
    stations = df.to_dict(orient='records')

    map = Kml()
    map.document.name = "Metra Stations"
    map.document.description = "Priority Formula: (([Total number of 'No' or 'NV' Senate votes adjacent to station] / [Total number of Senators adjacent to station]) * [Total number of Representatives adjacent to station]) + [Total number of 'No' or 'NV' Senate votes adjacent to station]"
    #top_folder = map.newfolder(name="Metra Stations")

    #priorities = df['Priority'].unique()
    #for priority in priorities:
    #currentFolder = top_folder.newfolder(name=f"Priority {priority}")
    #stations = df.loc[(df['Priority'] == priority)]

    #target_level = top_folder
    target_level = map.document #NOTE: Google MyMaps seems to require style to be placed in the Document level; style specified elsewhere doesn't seem to be rendered
    for station in stations:
        placemark = target_level.newpoint(name=station["Station"], description="", coords=[(station['X-Coord'], station['Y-Coord'])])
        placemark.iconstyle.color = get_heatmap_color(station['Priority'], minPriority, maxPriority, 'coolwarm')
        placemark.iconstyle.icon.href = 'https://www.gstatic.com/mapspro/images/stock/503-wht-blank_maps.png'
        for key in station.keys():
            if not key in ['Station', 'X-Coord', 'Y-Coord']:
                placemark.extendeddata.newdata(name=key, value=station[key])

    # Save the KML file
    output_path = os.path.join(os.getcwd(), f"{csv_name}.kml")
    map.save(output_path)
    return output_path
    

def kml_to_geojson(kml_path):
    print(f"Converting {kml_path} to GeoJSON...")
    output_dir = os.getcwd()
    kml_name = os.path.splitext(os.path.basename(kml_path))[0]

    #convert kml file to geojson
    geojson_data = kml2geojson.main.convert(kml_path, output_dir)

    #output
    if geojson_data:
        output_filepath = os.path.join(output_dir, f"{kml_name}.geojson")
        with open(output_filepath, 'w') as f:
            json.dump(geojson_data[0], f, indent=2)
        return output_filepath

    # for i, geojson_collection in enumerate(geojson_data):
    #     output_filename = f"{output_dir}/output_{i}.geojson"
    #     with open(output_filename, 'w') as f:
    #         json.dump(geojson_collection, f, indent=2)
    #     print(f"GeoJSON saved to: {output_filename}")

def main():

    parser = argparse.ArgumentParser(description="Handles report, map, and geojson generation for analyzing and mapping canvass priority for Metra stations")

    commands = parser.add_subparsers(dest="command", help="Available commands")

    report_command = commands.add_parser("report", help="Create a report of Metra stations")
    report_command.add_argument("townfile", help="GeoJSON file containing town boundaries")
    report_command.add_argument("districtfile", help="GeoJSON file containing Illinois General Assembly district boundaries")
    report_command.add_argument("type", choices=["flat", "normal"], default="flat", help="Report type")

    kml_command = commands.add_parser("kml", help="Create a KML file from a CSV file")
    kml_command.add_argument("input", help="CSV input file")

    kml_command = commands.add_parser("geojson", help="Create a geojson file from KML")
    kml_command.add_argument("input", help="KML input file")

    full_command = commands.add_parser("full", help="Generate a map of Metra station priorities for canvassing")
    full_command.add_argument("townfile", help="GeoJSON file containing town boundaries")
    full_command.add_argument("districtkml", help="KML file containing Illinois General Assembly district boundaries that needs conversion to geojson")

    args = parser.parse_args()

    if args.command == "report":
        file = run_report(args.townfile, args.districtfile, args.type)
        print(f"{file} created")
    elif args.command == "kml":
        file = create_kml(args.input)
        print(f"{file} created")
    elif args.command == "geojson":
        file = kml_to_geojson(args.input)
        print(f"{file} created")
    elif args.command == "full":
        town_file = args.townfile
        district_kml = args.districtkml
        district_file = kml_to_geojson(district_kml)
        report_file = run_report(town_file, district_file, "flat")
        kml_file = create_kml(report_file)
        print(f"{kml_file} created")

if __name__ == "__main__":
    main()
