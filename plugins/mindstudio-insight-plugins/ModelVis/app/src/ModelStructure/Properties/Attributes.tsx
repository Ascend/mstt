import { useContext } from "react"
import PropertiesContext from "./context"
import Attribute from "./Attribute"
import Divider from "./Divider"

type Props = {
  attributes: [string, AttrValue][]
}

const Attributes = ({ attributes }: Props) => {
  const { t } = useContext(PropertiesContext)

  if (!attributes.length) return null

  return <>
    <h1 className="my-4 font-medium">{t("panel.attrs")}</h1>
    <div className="flex flex-col gap-y-1.5">
      {attributes.map(([name, attr]) => <Attribute
        key={name} name={name} attr={attr}/>)}
    </div>

    <Divider/>
  </>
}

export default Attributes
