declare module 'react-plotly.js' {
  import { Component } from 'react';
  
  export interface PlotlyConfig {
    data: any[];
    layout?: any;
    config?: any;
    frames?: any[];
    onInitialized?: (figure: any, graphDiv: any) => void;
    onUpdate?: (figure: any, graphDiv: any) => void;
    onPurge?: (figure: any, graphDiv: any) => void;
    onError?: (err: any) => void;
    useResizeHandler?: boolean;
    className?: string;
    style?: React.CSSProperties;
  }

  export default class Plot extends Component<PlotlyConfig> {}
}
