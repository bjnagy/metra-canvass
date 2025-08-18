#assistance: https://gis.stackexchange.com/questions/427434/query-feature-service-on-esri-arcgis-rest-api-with-python-requests

import kml2geojson
import json
import sys
import os
from shapely import Point, Polygon, from_geojson
import requests
import pandas

def checkPolygon():

    # Geocode the address to get its latitude and longitude
    # (Replace this with your actual geocoding step using an API)
    address_lat, address_lon = 37.3861, -122.0839  # Example coordinates for Mountain View

    # Define the administrative zone as a polygon (replace with actual coordinates)
    # Example: a simplified polygon for Mountain View, CA
    mountain_view_polygon = Polygon([
        (-122.10, 37.40),
        (-122.05, 37.40),
        (-122.05, 37.35),
        (-122.10, 37.35),
        (-122.10, 37.40)
    ])
    print(mountain_view_polygon)

    # Create a Point object from the address coordinates
    address_point = Point(address_lon, address_lat)

    # Check if the point is within the polygon
    if mountain_view_polygon.contains(address_point):
        print("Address is within the administrative zone (Mountain View, CA)")
    else:
        print("Address is outside the administrative zone")

def sortFeatures(features):
    house = []
    senate = []
    for feature in features:
        if "NAMELSAD" in feature['properties']:
            if "State House" in feature['properties']['NAMELSAD']:
                house.append(feature)
            elif "State Senate" in feature['properties']['NAMELSAD']:
                senate.append(feature)
    return {'features': house}, {'features': senate}

def checkDistrict(point, districtGeoJSON, expectedDistrictPropName):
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

def getDistrictsByTown(townPoly, districtGeoJSON, expectedDistrictPropName):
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

def getTownPoly(towns, name):
    if name:
        for town in towns:
            if town['properties']['NAME'] == name.upper():
                return from_geojson(json.dumps(town['geometry']))

def getGAName(district, chamber, peopledf):
    results = peopledf.loc[(peopledf['district'] == int(district)) & (peopledf['chamber'] == chamber), ['name', 'party']].iloc[-1]
    return results['name'], results['party']

def getGAByPeopleId(peopleId, peopledf):
    results = peopledf.loc[(peopledf['people_id'] == int(peopleId)), ['name', 'party']].iloc[-1]
    if results:
        person = results.to_dict()
    else:
        person = {}
    return person

def getData(reportType='flat'):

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
        house, senate = sortFeatures(json.load(AHILmap)['features'])

    data = []
    if reportType == 'flat':
        for feature in stations.json()['features']:
            test_point = Point(feature['geometry']['coordinates'])
            houseNum = checkDistrict(test_point, house, 'NAME') #District_N
            senateNum = checkDistrict(test_point, senate, 'NAME')   #Dist_Num
            adjHouse = []
            adjSenate = []
            if feature['properties']['MUNI']:
                if "," in feature['properties']['MUNI']:
                    for muni in feature['properties']['MUNI'].split(','):
                        if "Chicago" not in muni:
                            townPoly = getTownPoly(towns, muni.strip())
                            adjHouse = [*adjHouse, *getDistrictsByTown(townPoly, house, 'NAME')]
                            adjSenate = [*adjSenate, *getDistrictsByTown(townPoly, senate, 'NAME')]
                            # adjHouse.append(getDistrictsByTown(townPoly, house, 'NAME'))
                            # adjSenate.append(getDistrictsByTown(townPoly, senate, 'NAME'))
                elif 'Chicago' not in feature['properties']['MUNI']:
                    townPoly = getTownPoly(towns, feature['properties']['MUNI'])
                    adjHouse = getDistrictsByTown(townPoly, house, 'NAME')
                    adjSenate = getDistrictsByTown(townPoly, senate, 'NAME')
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
            houseNum = checkDistrict(test_point, house, 'NAME') #District_N
            senateNum = checkDistrict(test_point, senate, 'NAME')   #Dist_Num
            adjHouse = []
            adjSenate = []
            if feature['properties']['MUNI']:
                if "," in feature['properties']['MUNI']:
                    for muni in feature['properties']['MUNI'].split(','):
                        if "Chicago" not in muni:
                            townPoly = getTownPoly(towns, muni.strip())
                            adjHouse = [*adjHouse, *getDistrictsByTown(townPoly, house, 'NAME')]
                            adjSenate = [*adjSenate, *getDistrictsByTown(townPoly, senate, 'NAME')]
                elif 'Chicago' not in feature['properties']['MUNI']:
                    townPoly = getTownPoly(towns, feature['properties']['MUNI'])
                    adjHouse = getDistrictsByTown(townPoly, house, 'NAME')
                    adjSenate = getDistrictsByTown(townPoly, senate, 'NAME')
            for adjNum in adjHouse:
                if adjNum == houseNum:
                    representsStation = True
                else:
                    representsStation = False
                name, party = getGAName(adjNum, 'House', peopledf)
                data.append({"Line": feature['properties']['LINE'], "Station": feature['properties']['STANAME'], "Municipality": feature['properties']['MUNI'], 'Chamber': 'House', 'District': adjNum, 'Member': name, 'Party': party, 'RepresentsStation': representsStation})
            for adjNum in adjSenate:
                if adjNum == senateNum:
                    representsStation = True
                else:
                    representsStation = False
                name, party = getGAName(adjNum, 'Senate', peopledf)
                data.append({"Line": feature['properties']['LINE'], "Station": feature['properties']['STANAME'], "Municipality": feature['properties']['MUNI'], 'Chamber': 'Senate', 'District': adjNum, 'Member': name, 'Party': party, 'RepresentsStation': representsStation})
        df = pandas.json_normalize(data)
    elif reportType == 'posteringRoute':
        votes = requests.get("https://api.legiscan.com/?key=c22aae17ed2f079c350eec94b2488c0a&op=getRollCall&id=1582793").json()['roll_call']['votes']
        #TODO: Integrate 'getGAByPeopleId' into process to get the number of non-Yes votes in the Senate
        for feature in stations.json()['features']:
            test_point = Point(feature['geometry']['coordinates'])
            houseNum = checkDistrict(test_point, house, 'NAME') #District_N
            senateNum = checkDistrict(test_point, senate, 'NAME')   #Dist_Num
            adjHouse = []
            adjSenate = []
            if feature['properties']['MUNI']:
                if "," in feature['properties']['MUNI']:
                    for muni in feature['properties']['MUNI'].split(','):
                        if "Chicago" not in muni:
                            townPoly = getTownPoly(towns, muni.strip())
                            adjHouse = [*adjHouse, *getDistrictsByTown(townPoly, house, 'NAME')]
                            adjSenate = [*adjSenate, *getDistrictsByTown(townPoly, senate, 'NAME')]
                            # adjHouse.append(getDistrictsByTown(townPoly, house, 'NAME'))
                            # adjSenate.append(getDistrictsByTown(townPoly, senate, 'NAME'))
                elif 'Chicago' not in feature['properties']['MUNI']:
                    townPoly = getTownPoly(towns, feature['properties']['MUNI'])
                    adjHouse = getDistrictsByTown(townPoly, house, 'NAME')
                    adjSenate = getDistrictsByTown(townPoly, senate, 'NAME')
                if houseNum in adjHouse: adjHouse.remove(houseNum)
                if senateNum in adjSenate: adjSenate.remove(senateNum)
            if feature['properties']['ADDRESS'] is not None:
                data.append({"Line": feature['properties']['LINE'], "Station": feature['properties']['STANAME'], "Address": feature['properties']['ADDRESS'] + "/n" + feature['properties']['ADDRESS2'], "GoogleMapsURL": feature['properties']['GOOGURL'], "Municipality": feature['properties']['MUNI'], "County": feature['properties']['COUNTY'], "TotalAdjacentElecteds": len(adjHouse) + len(adjSenate), "HouseRep": houseNum, "SenateRep": senateNum, "Adjacent House Districts": adjHouse, "Adjacent Senate Districts": adjSenate})
            # print(feature['properties']['LINE'], feature['properties']['STANAME'], feature['properties']['MUNI'], houseNum, senateNum, adjHouse, adjSenate)

        df = pandas.json_normalize(data)
        df['Adjacent House Districts'] = df['Adjacent House Districts'].apply(lambda x: ', '.join(x))
        df['Adjacent Senate Districts'] = df['Adjacent Senate Districts'].apply(lambda x: ', '.join(x))

    df.to_csv(f'{reportType}.csv', index=False)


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
        getData(sys.argv[1])
    else:
        getData()