import type { StatsBy } from "../../../logic/babyboxStats";
import { ResponsiveBar } from "@nivo/bar";

interface Props {
  data: StatsBy;
}

export default function ChildrenByHour({ data }: Props) {
  return (
    <div className="lg:w-3/5 w-full aspect-video pa-5 m-auto">
      <ResponsiveBar
        margin={{ top: 10, right: 0, bottom: 90, left: 40 }}
        colors={["#2e3c81", "#831843"]}
        colorBy="id"
        data={data}
        indexBy="x"
        keys={["Kluci", "Holky"]}
        valueScale={{ type: "linear", min: 0 }}
        enableGridX
        enableGridY
        enableLabel={false}
        axisTop={null}
        axisRight={null}
        axisBottom={{
          tickSize: 5,
          tickPadding: 5,
          legend: "Hodina",
          legendPosition: "middle",
          legendOffset: 82,
          tickRotation: -90,
        }}
        axisLeft={{
          legend: "Celkem",
          legendPosition: "middle",
          legendOffset: -30,
        }}
        labelSkipWidth={12}
        labelSkipHeight={12}
        legends={[]}
        role="application"
        ariaLabel="Nivo bar chart demo"
      />
    </div>
  );
}
