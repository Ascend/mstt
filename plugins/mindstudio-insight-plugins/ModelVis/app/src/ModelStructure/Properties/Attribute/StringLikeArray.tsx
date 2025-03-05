const StringLikeArray = ({ name, value }: AttrProps<"string-like-array">) =>
  <div
    className="flex justify-between">
    <div className="w-24">
      {name}
    </div>

    <div className="flex flex-1 flex-col">
      {value.map((t, i) => <div key={t + i}>
        {t}
      </div>)}
    </div>
  </div>

export default StringLikeArray
