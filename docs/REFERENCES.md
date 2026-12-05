# Tracksy design and engineering references

Reviewed 5 December 2026. The simulator implementation, interface, scenario rules and styling were written for Tracksy.

| Reference | What informed the implementation |
| --- | --- |
| [Freightos freight transit time calculator](https://www.freightos.com/freight-resources/transit-time-calculator/) | Compare cost and transit time on a specific lane. Tracksy presents alternatives together and distinguishes handling allowances from line-haul travel. |
| [Flexport shipment visibility and exception management](https://www.flexport.com/logistics/product-demo-video/) | Give a disruption an actionable consequence. The lab lets the user introduce rail delay and see whether cargo still meets a delivery promise. |
| [GitHub Pages documentation](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages) | Package the interactive portfolio demo as a static website that can be served independently of the operational backend. |
| [Render Blueprint specification](https://render.com/docs/blueprint-spec) | Defines the static publish directory and response headers used in render.yaml. |

## Model provenance

The speed, freight tariff and emissions assumptions for road, rail and air come from Tracksy's existing app/services/route_optimizer.py. The lane coordinates are reused from its shipment planner. The lab adds fixed handling assumptions and a user-controlled rail delay. These illustrative inputs are not measured carrier rates, timetables or emissions certifications.

The lab compares three full-load choices and one split (urgent cargo by air, remaining cargo by rail). Its recommendation is optimal only among these candidates under the displayed assumptions. Revenue, service guarantees, carrier availability, minimum consignment sizes and network routing are outside this model.
