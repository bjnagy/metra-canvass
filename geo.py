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

def get_member_by_id(peopleId, peopledf):
    #not used - ideally should be used for refactor to eliminate get_member_name
    results = peopledf.loc[(peopledf['people_id'] == int(peopleId))].iloc[-1]
    if results:
        person = results.to_dict()
    else:
        person = {}
    return person

def get_vote_tally(electeds, peopleVotesDf, voteTypes):
    results = peopleVotesDf.loc[(peopleVotesDf['vote_text'].isin(voteTypes)) & (peopleVotesDf['district'].isin(electeds))]
    return len(results)

def get_vote(districtNum, peopleVotesDf, chamber='Senate'):
    if not districtNum is None:
        results = peopleVotesDf.loc[(peopleVotesDf['district'] == int(districtNum)), ['vote_text']].iloc[-1] #(peopleVotesDf['chamber'] == chamber)
        return results['vote_text']
    else:
        return ""

def get_data(reportType='flat'):

    stations = requests.get('https://services3.arcgis.com/6LvtIYUSMXW8Tb6o/ArcGIS/rest/services/metra_stations_2018/FeatureServer/0/query?where=1%3D1&objectIds=&geometry=&geometryType=esriGeometryEnvelope&inSR=&spatialRel=esriSpatialRelIntersects&resultType=none&distance=0.0&units=esriSRUnit_Meter&relationParam=&returnGeodetic=false&outFields=*&returnGeometry=true&featureEncoding=esriDefault&multipatchOption=xyFootprint&maxAllowableOffset=&geometryPrecision=&outSR=&defaultSR=&datumTransformation=&applyVCSProjection=false&returnIdsOnly=false&returnUniqueIdsOnly=false&returnCountOnly=false&returnExtentOnly=false&returnQueryGeometry=false&returnDistinctValues=false&cacheHint=false&collation=&orderByFields=&groupByFieldsForStatistics=&outStatistics=&having=&resultOffset=&resultRecordCount=&returnZ=false&returnM=false&returnTrueCurves=false&returnExceededLimitFeatures=true&quantizationParameters=&sqlFormat=none&f=pgeojson&token=')
    #house = requests.get('https://services3.arcgis.com/6LvtIYUSMXW8Tb6o/ArcGIS/rest/services/Illinois_House_Districts/FeatureServer/0/query?where=1%3D1&objectIds=&geometry=&geometryType=esriGeometryEnvelope&inSR=&spatialRel=esriSpatialRelIntersects&resultType=none&distance=0.0&units=esriSRUnit_Meter&relationParam=&returnGeodetic=false&outFields=*&returnGeometry=true&returnCentroid=false&returnEnvelope=false&featureEncoding=esriDefault&multipatchOption=xyFootprint&maxAllowableOffset=&geometryPrecision=&outSR=&defaultSR=&datumTransformation=&applyVCSProjection=false&returnIdsOnly=false&returnUniqueIdsOnly=false&returnCountOnly=false&returnExtentOnly=false&returnQueryGeometry=false&returnDistinctValues=false&cacheHint=false&collation=&orderByFields=&groupByFieldsForStatistics=&outStatistics=&having=&resultOffset=&resultRecordCount=&returnZ=false&returnM=false&returnTrueCurves=false&returnExceededLimitFeatures=true&quantizationParameters=&sqlFormat=none&f=pgeojson&token=')
    #senate = requests.get('https://services3.arcgis.com/6LvtIYUSMXW8Tb6o/ArcGIS/rest/services/Illinois_Senate_Districts/FeatureServer/0/query?where=1%3D1&objectIds=&geometry=&geometryType=esriGeometryEnvelope&inSR=&spatialRel=esriSpatialRelIntersects&resultType=none&distance=0.0&units=esriSRUnit_Meter&relationParam=&returnGeodetic=false&outFields=*&returnGeometry=true&returnCentroid=false&returnEnvelope=false&featureEncoding=esriDefault&multipatchOption=xyFootprint&maxAllowableOffset=&geometryPrecision=&outSR=&defaultSR=&datumTransformation=&applyVCSProjection=false&returnIdsOnly=false&returnUniqueIdsOnly=false&returnCountOnly=false&returnExtentOnly=false&returnQueryGeometry=false&returnDistinctValues=false&cacheHint=false&collation=&orderByFields=&groupByFieldsForStatistics=&outStatistics=&having=&resultOffset=&resultRecordCount=&returnZ=false&returnM=false&returnTrueCurves=false&returnExceededLimitFeatures=true&quantizationParameters=&sqlFormat=none&f=pgeojson&token=')
    people = requests.get('https://api.legiscan.com/?key=c22aae17ed2f079c350eec94b2488c0a&op=getSessionPeople&id=2176').json()['sessionpeople']['people']
    peopledf = pandas.json_normalize(people)
    peopledf['chamber'] = peopledf['district'].apply(lambda x: 'Senate' if 'SD-' in x else 'House')
    peopledf['district'] = peopledf['district'].apply(lambda x: int(x.replace('SD-', '')) if 'SD-' in x else int(x.replace('HD-', '')))

    with open('Illinois_Towns.geojson', 'r') as idotTowns:
        towns = json.load(idotTowns)['features']

    with open('output_0.geojson', 'r') as AHILmap:
        house, senate = sort_features(json.load(AHILmap)['features'])

    data = []
    if reportType == 'flat':
        for feature in stations.json()['features']:
            test_point = Point(feature['geometry']['coordinates'])
            houseNum = check_district(test_point, house, 'NAME') #District_N
            senateNum = check_district(test_point, senate, 'NAME')   #Dist_Num
            adjHouse = []
            adjSenate = []
            if feature['properties']['MUNI']:
                if "," in feature['properties']['MUNI']:
                    for muni in feature['properties']['MUNI'].split(','):
                        if "Chicago" not in muni:
                            townPoly = get_town_poly(towns, muni.strip())
                            adjHouse = [*adjHouse, *get_districts_by_town(townPoly, house, 'NAME')]
                            adjSenate = [*adjSenate, *get_districts_by_town(townPoly, senate, 'NAME')]
                            # adjHouse.append(get_districts_by_town(townPoly, house, 'NAME'))
                            # adjSenate.append(get_districts_by_town(townPoly, senate, 'NAME'))
                elif 'Chicago' not in feature['properties']['MUNI']:
                    townPoly = get_town_poly(towns, feature['properties']['MUNI'])
                    adjHouse = get_districts_by_town(townPoly, house, 'NAME')
                    adjSenate = get_districts_by_town(townPoly, senate, 'NAME')
                if houseNum in adjHouse: adjHouse.remove(houseNum)
                if senateNum in adjSenate: adjSenate.remove(senateNum)
            data.append({"Line": feature['properties']['LINE'], "Station": feature['properties']['STANAME'], "Municipality": feature['properties']['MUNI'], "House": houseNum, "Senate": senateNum, "Adjacent House Districts": adjHouse, "Adjacent Senate Districts": adjSenate})
            # print(feature['properties']['LINE'], feature['properties']['STANAME'], feature['properties']['MUNI'], houseNum, senateNum, adjHouse, adjSenate)
    
        df = pandas.json_normalize(data)
        df['Adjacent House Districts'] = df['Adjacent House Districts'].apply(lambda x: ', '.join(x))
        df['Adjacent Senate Districts'] = df['Adjacent Senate Districts'].apply(lambda x: ', '.join(x))
    elif reportType == 'expanded':
        for feature in stations.json()['features']:
            test_point = Point(feature['geometry']['coordinates'])
            houseNum = check_district(test_point, house, 'NAME') #District_N
            senateNum = check_district(test_point, senate, 'NAME')   #Dist_Num
            adjHouse = []
            adjSenate = []
            if feature['properties']['MUNI']:
                if "," in feature['properties']['MUNI']:
                    for muni in feature['properties']['MUNI'].split(','):
                        if "Chicago" not in muni:
                            townPoly = get_town_poly(towns, muni.strip())
                            adjHouse = [*adjHouse, *get_districts_by_town(townPoly, house, 'NAME')]
                            adjSenate = [*adjSenate, *get_districts_by_town(townPoly, senate, 'NAME')]
                elif 'Chicago' not in feature['properties']['MUNI']:
                    townPoly = get_town_poly(towns, feature['properties']['MUNI'])
                    adjHouse = get_districts_by_town(townPoly, house, 'NAME')
                    adjSenate = get_districts_by_town(townPoly, senate, 'NAME')
            for adjNum in adjHouse:
                if adjNum == houseNum:
                    representsStation = True
                else:
                    representsStation = False
                name, party = get_member_name(adjNum, 'House', peopledf)
                data.append({"Line": feature['properties']['LINE'], "Station": feature['properties']['STANAME'], "Municipality": feature['properties']['MUNI'], 'Chamber': 'House', 'District': adjNum, 'Member': name, 'Party': party, 'RepresentsStation': representsStation})
            for adjNum in adjSenate:
                if adjNum == senateNum:
                    representsStation = True
                else:
                    representsStation = False
                name, party = get_member_name(adjNum, 'Senate', peopledf)
                data.append({"Line": feature['properties']['LINE'], "Station": feature['properties']['STANAME'], "Municipality": feature['properties']['MUNI'], 'Chamber': 'Senate', 'District': adjNum, 'Member': name, 'Party': party, 'RepresentsStation': representsStation})
        df = pandas.json_normalize(data)
    elif reportType == 'posteringRoute':
        votes = requests.get("https://api.legiscan.com/?key=c22aae17ed2f079c350eec94b2488c0a&op=getRollCall&id=1582793").json()['roll_call']['votes']
        votesdf = pandas.json_normalize(votes)
        peopleVotesDf = pandas.merge(peopledf, votesdf,how='left', on='people_id')
        peopleVotesDf = peopleVotesDf.loc[(peopleVotesDf['chamber'] == 'Senate')]
        tallyVoteType = ['Nay','NV']
        for feature in stations.json()['features']:
            test_point = Point(feature['geometry']['coordinates'])
            houseNum = check_district(test_point, house, 'NAME') #District_N
            senateNum = check_district(test_point, senate, 'NAME')   #Dist_Num
            adjHouse = []
            adjSenate = []
            totalAdjacentSenate = 0
            totalAdjacentHouse = 0
            nonYesSenateVoteTally = 0
            priority = 0.0
            senatorVote = ""
            if feature['properties']['MUNI']:
                if "," in feature['properties']['MUNI']:
                    for muni in feature['properties']['MUNI'].split(','):
                        if "Chicago" not in muni:
                            townPoly = get_town_poly(towns, muni.strip())
                            adjHouse = [*adjHouse, *get_districts_by_town(townPoly, house, 'NAME')]
                            adjSenate = [*adjSenate, *get_districts_by_town(townPoly, senate, 'NAME')]
                            # adjHouse.append(get_districts_by_town(townPoly, house, 'NAME'))
                            # adjSenate.append(get_districts_by_town(townPoly, senate, 'NAME'))
                elif 'Chicago' not in feature['properties']['MUNI']:
                    townPoly = get_town_poly(towns, feature['properties']['MUNI'])
                    adjHouse = get_districts_by_town(townPoly, house, 'NAME')
                    adjSenate = get_districts_by_town(townPoly, senate, 'NAME')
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
                priority = ((nonYesSenateVoteTally / totalAdjacentSenate) * totalAdjacentHouse) + nonYesSenateVoteTally
                if senatorVote in tallyVoteType:
                    priority = priority + 1

            if feature['properties']['ADDRESS'] is not None:
                data.append({"Line": feature['properties']['LINE'], "Station": feature['properties']['STANAME'], "Address": feature['properties']['ADDRESS'] + "\n" + feature['properties']['ADDRESS2'], "GoogleMapsURL": feature['properties']['GOOGURL'], "X-Coord": test_point.x, "Y-Coord": test_point.y, "Municipality": feature['properties']['MUNI'], "County": feature['properties']['COUNTY'], "TotalAdjacentSenate": totalAdjacentSenate, "NonYesSenateVoteTally": nonYesSenateVoteTally, "TotalAdjacentHouse": totalAdjacentHouse, "Priority": priority, "SenatorVote": senatorVote, "HouseDistrict": houseNum, "SenateDistrict": senateNum, "Adjacent House Districts": adjHouse, "Adjacent Senate Districts": adjSenate})

            # print(feature['properties']['LINE'], feature['properties']['STANAME'], feature['properties']['MUNI'], houseNum, senateNum, adjHouse, adjSenate)

        df = pandas.json_normalize(data)
        df['Adjacent House Districts'] = df['Adjacent House Districts'].apply(lambda x: ', '.join(x))
        df['Adjacent Senate Districts'] = df['Adjacent Senate Districts'].apply(lambda x: ', '.join(x))

    df.to_csv(f'{reportType}.csv', index=False)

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

def create_kml(filePath, outputName):

    df = pandas.read_csv(filePath)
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
    target_level = map.document #NOTE: Google MyMaps seems to require style to be placed in the Document level
    for station in stations:
        placemark = target_level.newpoint(name=station["Station"], description="", coords=[(station['X-Coord'], station['Y-Coord'])])
        #print(station['Priority'], minPriority, maxPriority)
        placemark.iconstyle.color = get_heatmap_color(station['Priority'], minPriority, maxPriority, 'coolwarm')
        placemark.iconstyle.icon.href = 'https://www.gstatic.com/mapspro/images/stock/503-wht-blank_maps.png'
        for key in station.keys():
            if not key in ['Station', 'X-Coord', 'Y-Coord']:
                placemark.extendeddata.newdata(name=key, value=station[key])

    # Save the KML file
    map.save(f"{outputName}.kml")


def main(kmlPath):

    # # Path to your KML file
    # kml_file_path = 'path/to/your/input.kml'

    # Output directory for GeoJSON
    output_directory = os.getcwd() #'path/to/output/geojson_files'

    # Convert KML to GeoJSON
    # The function returns a list of dictionaries, where each dictionary represents a GeoJSON FeatureCollection
    geojson_data = kml2geojson.main.convert(kmlPath, output_directory)

    # You can now work with the geojson_data object, for example, print it or save it to a file
    for i, geojson_collection in enumerate(geojson_data):
        output_filename = f"{output_directory}/output_{i}.geojson"
        with open(output_filename, 'w') as f:
            json.dump(geojson_collection, f, indent=2)
        print(f"GeoJSON saved to: {output_filename}")

if __name__ == "__main__":
    # main(sys.argv[1])
    if len(sys.argv) == 2:
        get_data(sys.argv[1])
    elif sys.argv[1] == "map":
        create_kml(sys.argv[2], sys.argv[3])
    else:
        get_data()