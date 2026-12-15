export const junctionMap={
  "sourceFigure": "https://github.com/tjiiv-cprg/Road-Intersection-Re-ID/blob/master/images/Campus_Intersection.png",
  "sourcePaper": "https://doi.org/10.3390/s20226515",
  "method": "Manual topological cross-match of Figure 7 numbered junction centers to OSM named roads; affine fit in local meters; centers of divided roads averaged.",
  "fitResidualRmsMeters": 1.153,
  "fitResidualMaxMeters": 1.779,
  "limitations": "Internal map fit residual is not measured GPS accuracy; no image-level camera pose, scale, or current-state certification. Road junction anchors approximate.",
  "junctions": [
    {
      "id": 0,
      "lat": 31.291345,
      "lon": 121.208677,
      "name": "嘉四路 × 同乙路",
      "osmWays": [
        266345023,
        266345024,
        585573729
      ]
    },
    {
      "id": 1,
      "lat": 31.291394,
      "lon": 121.207147,
      "name": "嘉四路 × 同甲路",
      "osmWays": [
        164316012,
        164316056,
        585573729
      ]
    },
    {
      "id": 2,
      "lat": 31.291479,
      "lon": 121.205598,
      "name": "嘉四路 × 李庄环路",
      "osmWays": [
        164316010,
        164316056
      ]
    },
    {
      "id": 3,
      "lat": 31.290312,
      "lon": 121.206442,
      "name": "嘉三路 × 同甲路",
      "osmWays": [
        164316012,
        585573728,
        585573730,
        585573733
      ]
    },
    {
      "id": 4,
      "lat": 31.290266,
      "lon": 121.208076,
      "name": "嘉三路 × 同乙路",
      "osmWays": [
        266345023,
        585573711,
        585573727,
        585573728
      ]
    },
    {
      "id": 5,
      "lat": 31.2892625,
      "lon": 121.207293,
      "name": "嘉二路 × 同乙路",
      "osmWays": [
        585573719,
        585573720,
        585573727,
        585573738
      ],
      "note": "divided road midpoint"
    },
    {
      "id": 6,
      "lat": 31.289289,
      "lon": 121.2057435,
      "name": "嘉二路 × 同甲路",
      "osmWays": [
        585573730,
        585573736,
        585573737,
        585573738,
        585573739
      ],
      "note": "divided road midpoint"
    },
    {
      "id": 7,
      "lat": 31.291311,
      "lon": 121.209915,
      "name": "嘉四路 × 同丙路",
      "osmWays": [
        266345024,
        585573709,
        585573710,
        993386741
      ]
    }
  ]
};
export const junctionName=id=>junctionMap.junctions.find(j=>j.id===Number(id))?.name||'';
