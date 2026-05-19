# Traffic Flow to Travel Time Conversion (v1.0)

## The Core Question

**If you know the traffic flow on a link (e.g., number of vehicles per hour), how do you estimate the travel time on that link?**

When calculating the travel time, the standard formula is used for each segment of the route (i.e., each link), and the time delay for each intersection is added to this result:

```
time = distance / speed
```

When calculating the time for each segment, a different speed is used; this speed is affected by the predicted traffic flow.

## Key Assumptions

When calculating the speed of the SCATS site, we'll make the following assumption:
- Between two SCATS sites, the flow is calculated from the starting SCATS site.

## Traffic Model & Speed Calculation

Using traffic flow prediction, a traffic model was created for the conversion between traffic flow and speed. This is to determine the speed between each SCATS site. 

> **More information:** Read about the [Fundamental Diagram of Traffic Flow](https://en.wikipedia.org/wiki/Fundamental_diagram_of_traffic_flow).

*(Reference: Figure 1 - Graph function that converts from flow to speed)*

> **Note:** The quadratic equation discussed below is an (over)simplified version of the fundamental diagram, but we’ll use it for the purpose of Assignment 2B.

### Speed vs. Flow Relationship

As the relationship between speed and flow is parabolic, there are two speeds for every flow rate (as distinguished by green and red lines on the graph). Thus, it is broken up into two functions:
- **Green Line:** Represents the equation when the road is **under capacity**.
- **Red Line:** Represents the speed when the road is **over capacity**.

The turning point of the parabola corresponds to the road's flow and speed at capacity. The values of **1500 vehicles/hour** and **32 km/hr** do not represent the flow of the actual traffic network but were chosen as they effectively demonstrate how traffic conditions affect the routing.

### Speed Limit Constraints

- The blue dashed line represents the speed limit.
- When the flow is **at or below 351 vehicles per hour**, the expected speed is above the speed limit, so the speed is **capped at 60 km/hr**.
- When the flow is **above 351 vehicles per hour**, the traffic is high, and there are too many cars on the road to drive at the speed limit, so the expected speed (calculated from the model) is used in the time calculation.

## Further Assumptions

When producing this graph, some more assumptions are made:
- Each road in the network has the same speed and flow at capacity.
- The traffic at each segment is assumed to be **under capacity** (on the green line).

## Mathematical Relationship

To summarise, the relationship between flow and speed can be captured by the following function:

```math
flow = -1.4648375 * (speed)^2 + 93.75 * (speed)
```

When estimating the speed from the predicted flow, you’ll need to determine whether the flow falls into the **red (congested road)** or **green (under capacity)** part of the curve and compute the corresponding speed.
