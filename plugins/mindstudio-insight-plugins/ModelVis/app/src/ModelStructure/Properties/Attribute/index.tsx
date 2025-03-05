import StringLike from "./StringLike"
import StringLikeArray from "./StringLikeArray"
import TensorVals from "./TensorVals"
import TensorsTuple from "./TensorsTuple"

type Props = {
  name: string
  attr: AttrValue
}

const Attribute = ({ name, attr }: Props) => {
  const { type, value } = attr

  switch (type) {
    case "string-like":
    case "tensor-val":
      return <StringLike name={name} value={value}/>
    case "string-like-array":
      return <StringLikeArray name={name} value={value}/>
    case "tensor-vals":
      return <TensorVals name={name} value={value}/>
    case "tensors-tuple":
      return <TensorsTuple name={name} value={value}/>
    default:
      break
  }
}

export default Attribute
