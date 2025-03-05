const TensorsTuple = ({ name, value }: AttrProps<"tensors-tuple">) => <div
  className="flex justify-between">
  <div className="w-24">
    {name}
  </div>

  <div className="flex flex-1 flex-col">
    {value.map((tensors, i) =>
      <div key={i} className="flex pl-2">
        <div className="font-medium text-gray-400">
          -
        </div>

        {tensors.map((tensor, j) =>
          <div key={j} className="ml-2 flex">
            <div className="mr-1 h-1 w-1 self-center rounded-full bg-gray-500"/>
            <div>
              {tensor}
            </div>
          </div>)}
      </div>)}
  </div>
</div>

export default TensorsTuple
